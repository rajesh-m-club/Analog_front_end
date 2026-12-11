"""
AFE-PRD-001 — Clean Human-Readable Qucs-S Schematic Generator
Builds clean, modular, non-overlapping Qucs-S 26.1.1 schematics with fast
embedded simulations (.DC, .AC, .NOISE, .TR), <Eqn>, and result diagrams (<Rect>, <Tab>):
  1. phase14/phase14_rev1_afe_{G10,G100,G1000}.sch          (Task 01 22-Ohm / +/-12V architecture)
  2. phase14/task04/phase14_task04_final_optionB_{G10,G100,G1000}.sch
     (Final Frozen Option B: unified U4 OPA828, +/-14.5V rails, Task 04 REF_BUF 1 MHz ECO)
Exports via qucs-s.exe -n --ngspice and runs full ngspice verification on every mode.
"""
import os
import re
import shutil
import subprocess
import numpy as np

QUCS_S = os.environ.get("QUCS_S_EXE", shutil.which("qucs-s") or r"C:\Program Files\Qucs-S\bin\qucs-s.exe")
NGSPICE = os.environ.get("NGSPICE_EXE", shutil.which("ngspice_con") or shutil.which("ngspice") or r"C:\Program Files\Qucs-S\bin\ngspice_con.exe")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
P14_SCH = os.path.join(ROOT, "design", "schematics")
T04_SCH = P14_SCH
SIM_DIR = os.path.join(ROOT, "_sim_work", "task04", "clean_sch_check")

os.makedirs(T04_SCH, exist_ok=True)
os.makedirs(SIM_DIR, exist_ok=True)


class SchBuilder:
    def __init__(self, sch_name, title, subtitle, meta_right):
        self.sch_name = sch_name
        self.title = title
        self.subtitle = subtitle
        self.meta_right = meta_right
        self.comps = []
        self.wires = []
        self.diags = []
        self.paints = []

    def add_comp(self, line):
        self.comps.append("  " + line.strip())

    def add_wire(self, x1, y1, x2, y2, label="", lx=0, ly=0):
        if x1 == x2 and y1 == y2 and not label:
            return
        self.wires.append(f'  <{x1} {y1} {x2} {y2} "{label}" {lx} {ly} 0 "">')

    def add_gnd(self, x, y):
        self.add_comp(f"<GND * 1 {x} {y} 0 0 0 0>")

    def add_r(self, name, x, y, val, rot=0, tx=None, ty=None):
        if tx is None:
            tx, ty = (-30, -54) if rot == 0 else (18, -22)
        elif rot == 0 and ty < 0 and ty > -52:
            ty = -54
        elif rot == 0 and ty > 0 and ty < 18:
            ty = 18
        self.add_comp(
            f'<R {name} 1 {x} {y} {tx} {ty} 0 {rot} "{val}" 1 "26.85" 0 "0.0" 0 "0.0" 0 "26.85" 0 "european" 0>'
        )

    def add_c(self, name, x, y, val, rot=0, tx=None, ty=None):
        if tx is None:
            tx, ty = (-28, -54) if rot == 0 else (18, -22)
        elif rot == 0 and ty < 0 and ty > -52:
            ty = -54
        elif rot == 0 and ty > 0 and ty < 18:
            ty = 18
        self.add_comp(
            f'<C {name} 1 {x} {y} {tx} {ty} 0 {rot} "{val}" 1 "" 0 "neutral" 0>'
        )

    def add_vdc(self, name, x, y, val, tx=18, ty=-24):
        self.add_comp(f'<Vdc {name} 1 {x} {y} {tx} {ty} 0 1 "{val}" 1>')

    def add_vac(self, name, x, y, amp, freq="10 kHz", tx=20, ty=-24):
        self.add_comp(
            f'<Vac {name} 1 {x} {y} {tx} {ty} 0 1 "{amp}" 1 "{freq}" 0 "0" 0 "0" 0 "0" 0 "0" 0>'
        )

    def add_vcvs(self, name, x, y, gain, tx=-26, ty=36):
        self.add_comp(f'<VCVS {name} 1 {x} {y} {tx} {ty} 0 0 "{gain}" 1 "0" 1>')

    def add_opamp(self, name, x, y, lib_rel, tx=-54, ty=-56):
        # Set File parameter visibility=0 so path text never collides with wires
        self.add_comp(f'<Sub {name} 1 {x} {y} {tx} {ty} 0 0 "{lib_rel}" 0>')
        # Clean power stubs upward/downward clear of ID text
        self.add_wire(x, y - 40, x, y - 60, "VCC", x + 6, y - 62)
        self.add_wire(x, y + 40, x, y + 60, "VEE", x + 6, y + 48)

    def add_box(self, x, y, w, h, title_text, color="#334155"):
        # Dashed outline rectangle (filled=0) + clean top-left section label
        self.paints.append(f"<Rectangle {x} {y} {w} {h} {color} 1 2 #ffffff 1 0>")
        self.paints.append(f'<Text {x + 12} {y + 10} 10 {color} 0 "{title_text}">')

    def add_text(self, x, y, size, color, txt):
        self.paints.append(f'<Text {x} {y} {size} {color} 0 "{txt}">')

    def build_text(self):
        base = os.path.splitext(self.sch_name)[0]
        header = [
            "<Qucs Schematic 26.1.1>",
            "<Properties>",
            "  <View=-40,-40,2700,1620,0.46,0,0>",
            "  <Grid=10,10,1>",
            f"  <DataSet={base}.dat>",
            f"  <DataDisplay={base}.dpl>",
            "  <OpenDisplay=0>",
            f"  <Script={base}.m>",
            "  <RunScript=0>",
            "  <showFrame=0>",
            f"  <FrameText0={base}>",
            f"  <FrameText1={self.title}>",
            f"  <FrameText2={self.subtitle}>",
            "  <FrameText3=Qucs-S 26.1.1 / ngspice-46>",
            "</Properties>",
            "<Symbol>",
            "</Symbol>",
        ]
        # Outer frame + title banner
        frame_paints = [
            "<Rectangle 20 20 2600 1520 #1e293b 2 1 #ffffff 0 0>",
            "<Line 20 100 2600 0 #1e293b 1 1>",
            f'<Text 40 32 15 #0f172a 0 "{self.title}">',
            f'<Text 40 66 10 #475569 0 "{self.subtitle}">',
            f'<Text 1960 40 10 #0f172a 0 "{self.meta_right}">',
        ]
        lines = (
            header
            + ["<Components>"]
            + self.comps
            + ["</Components>", "<Wires>"]
            + self.wires
            + ["</Wires>", "<Diagrams>"]
            + self.diags
            + ["</Diagrams>", "<Paintings>"]
            + ["  " + p for p in (frame_paints + self.paints)]
            + ["</Paintings>"]
        )
        return "\n".join(lines) + "\n"


def build_afe_sch(mode_tag, arch_kind, out_path):
    """
    arch_kind: 'task01_rev1' or 'task04_optionB'
    """
    is_optB = (arch_kind == "task04_optionB")
    lib_prefix = "./lib/" if is_optB else "../lib/"

    cfg = {
        "G10": {
            "R1": "499 Ohm", "Rtap": "21.0105 Ohm", "RG3": "10.5053 Ohm",
            "Rin": "2 kOhm", "Rf": "1 kOhm",
            "Cf": "18 pF" if is_optB else "15 pF",
            "Vac_amp": "100 mV",
            "kelvin_inner": False,
            "gain_db_y": (0.0, 10.0, 30.0),
        },
        "G100": {
            "R1": "499 Ohm", "Rtap": "21.0105 Ohm", "RG3": "10.5053 Ohm",
            "Rin": "1 kOhm", "Rf": "5 kOhm",
            "Cf": "4.7 pF",
            "Vac_amp": "10 mV",
            "kelvin_inner": False,
            "gain_db_y": (20.0, 10.0, 50.0),
        },
        "G1000": {
            "R1": "499 Ohm", "Rtap": "21.0105 Ohm", "RG3": "10.5053 Ohm",
            "Rin": "500 Ohm", "Rf": "5 kOhm",
            "Cf": "4.7 pF",
            "Vac_amp": "1 mV",
            "kelvin_inner": True,
            "gain_db_y": (40.0, 10.0, 70.0),
        },
    }[mode_tag]

    rail_v = "14.5 V" if is_optB else "12 V"
    rail_vn = "-14.5 V" if is_optB else "-12 V"
    fname = os.path.basename(out_path)

    if is_optB:
        title = f"AFE-PRD-001 Rev 1 Final Frozen Option B — Mode {mode_tag} (+/-14.5 V Rails, Unified U4 OPA828, REF_BUF 1 MHz ECO)"
        subtitle = "Signal Flow: Differential Stimulus -> Protection/EMI -> Stage 1 INA (U1/U2 OPA211) -> Stage 2 Subtractor (U3 OPA211) -> Stage 3 Buffer (U4 OPA828) -> Load"
        meta_r = f"Mode: {mode_tag} | Rails: +/-14.5 V | Riso: 15 Ohm | Rev 1 Option B"
    else:
        title = f"AFE-PRD-001 Phase 14 Rev 1.1 (Task 01) — Mode {mode_tag} (+/-12 V Rails, 22 Ohm Output Isolation Dual-FB)"
        subtitle = "Signal Flow: Differential Stimulus -> Protection/EMI -> Stage 1 INA (U1/U2 OPA211) -> Stage 2 Subtractor (U3 OPA211) -> 22 Ohm R_out_iso -> Load"
        meta_r = f"Mode: {mode_tag} | Rails: +/-12.0 V | Riso: 22 Ohm | Task 01"

    b = SchBuilder(fname, title, subtitle, meta_r)

    # =========================================================================
    # ROW 1 (y = 120..440): POWER RAILS & REFERENCE / CALIBRATION SUBSYSTEM
    # =========================================================================
    b.add_box(40, 120, 460, 330, "1. POWER SUPPLIES & LOCAL DECOUPLING")
    b.add_vdc("VCC_SRC", 110, 260, rail_v, tx=18, ty=-24)
    b.add_gnd(110, 320)
    b.add_wire(110, 290, 110, 320)
    b.add_wire(110, 200, 110, 230, "VCC", 100, 180)
    b.add_wire(110, 200, 210, 200)
    b.add_c("Cdec_P1", 210, 260, "100 nF", rot=1, tx=18, ty=-20)
    b.add_wire(210, 200, 210, 230)
    b.add_gnd(210, 320)
    b.add_wire(210, 290, 210, 320)

    b.add_vdc("VEE_SRC", 320, 260, rail_vn, tx=18, ty=-24)
    b.add_gnd(320, 320)
    b.add_wire(320, 290, 320, 320)
    b.add_wire(320, 200, 320, 230, "VEE", 310, 180)
    b.add_wire(320, 200, 420, 200)
    b.add_c("Cdec_N1", 420, 260, "100 nF", rot=1, tx=18, ty=-20)
    b.add_wire(420, 200, 420, 230)
    b.add_gnd(420, 320)
    b.add_wire(420, 290, 420, 320)

    b.add_box(530, 120, 2070, 330, "2. REFERENCE BUFFER & AD5542A BIPOLAR OFFSET CALIBRATION DAC (OPA189)")
    # U_REFBUF stage
    b.add_vdc("V_ADR", 590, 270, "0 V", tx=-46, ty=-24)
    b.add_gnd(590, 320)
    b.add_wire(590, 300, 590, 320)
    b.add_wire(590, 240, 640, 240)
    b.add_r("R_adr_ns", 670, 240, "1.5446 MOhm", rot=0, tx=-36, ty=-54)
    b.add_wire(700, 240, 790, 240)
    b.add_opamp("U_REFBUF", 830, 260, lib_prefix + "OPAx189_wrap.sch", tx=-64, ty=-58)
    b.add_wire(890, 260, 930, 260, "VREF_BUF", 900, 236)
    b.add_wire(930, 260, 960, 260)
    # Unity feedback below VEE (y=360)
    b.add_wire(760, 280, 790, 280)
    b.add_wire(760, 280, 760, 360)
    b.add_wire(760, 360, 930, 360)
    b.add_wire(930, 260, 930, 360)

    # U_BIP stage (inverting summer around VREF_BUF and V_DAC_UNI)
    b.add_vdc("V_DAC_UNI", 1070, 270, "0 V", tx=-74, ty=-24)
    b.add_gnd(1070, 320)
    b.add_wire(1070, 300, 1070, 320)
    b.add_wire(1070, 240, 1140, 240)
    b.add_r("R_dac_r2r", 1170, 240, "6.25 kOhm", rot=0, tx=-30, ty=-54)
    b.add_wire(1200, 240, 1310, 240)

    b.add_wire(1050, 350, 1140, 350, "VREF_BUF", 1030, 326)
    b.add_r("R_inv10k", 1170, 350, "10 kOhm", rot=0, tx=-28, ty=-54)
    b.add_wire(1200, 350, 1260, 350)
    b.add_wire(1260, 280, 1260, 350)
    b.add_wire(1260, 280, 1310, 280)

    b.add_opamp("U_BIP", 1350, 260, lib_prefix + "OPAx189_wrap.sch", tx=-58, ty=-58)
    b.add_wire(1410, 260, 1460, 260, "V_BIP", 1425, 236)
    b.add_wire(1460, 260, 1530, 260)
    # R_fb10k cleanly below VEE (y=390)
    b.add_r("R_fb10k", 1350, 390, "10 kOhm", rot=0, tx=-28, ty=-54)
    b.add_wire(1260, 350, 1260, 390)
    b.add_wire(1260, 390, 1320, 390)
    b.add_wire(1380, 390, 1460, 390)
    b.add_wire(1460, 260, 1460, 390)

    # U_CAL stage (divider + LPF + Ref Driver)
    b.add_r("R_div1", 1560, 260, "7 kOhm", rot=0, tx=-26, ty=-54)
    b.add_wire(1590, 260, 1650, 260)
    b.add_r("R_div2", 1650, 310, "1 kOhm", rot=1, tx=16, ty=-20)
    b.add_wire(1650, 260, 1650, 280)
    b.add_gnd(1650, 360)
    b.add_wire(1650, 340, 1650, 360)

    b.add_r("R_lpf", 1730, 260, "10 kOhm", rot=0, tx=-28, ty=-54)
    b.add_wire(1650, 260, 1700, 260)
    b.add_wire(1760, 260, 1820, 260)
    b.add_c("C_lpf", 1820, 310, "1 uF", rot=1, tx=14, ty=-20)
    b.add_wire(1820, 260, 1820, 280)
    b.add_gnd(1820, 360)
    b.add_wire(1820, 340, 1820, 360)

    b.add_wire(1820, 260, 1900, 260)
    b.add_wire(1900, 240, 1900, 260)
    b.add_wire(1900, 240, 1970, 240)
    b.add_opamp("U_CAL", 2010, 260, lib_prefix + "OPAx189_wrap.sch", tx=-58, ty=-58)

    if is_optB:
        # Task 04 REF_BUF 1 MHz Dual-FB + Bypass ECO
        b.add_wire(1920, 280, 1970, 280, "CAL_INV", 1915, 290)
        b.add_wire(2070, 260, 2110, 260, "CAL_DRV", 2065, 236)
        b.add_wire(2110, 260, 2140, 260)
        b.add_r("R_cal_iso", 2170, 260, "4.7 Ohm", rot=0, tx=-28, ty=-54)
        b.add_wire(2200, 260, 2300, 260, "REF_BUF", 2225, 236)
        # Dual feedback cleanly below VEE stub (VEE ends at y=320)
        b.add_wire(1920, 280, 1920, 360)
        b.add_wire(1920, 360, 1920, 420)
        b.add_c("C_cal_fb", 2040, 360, "47 nF", rot=0, tx=-24, ty=-52)
        b.add_wire(1920, 360, 2010, 360)
        b.add_wire(2070, 360, 2110, 360)
        b.add_wire(2110, 260, 2110, 360)
        b.add_r("R_cal_fb", 2040, 420, "1 kOhm", rot=0, tx=-26, ty=-52)
        b.add_wire(1920, 420, 2010, 420)
        b.add_wire(2070, 420, 2300, 420)
        b.add_wire(2300, 260, 2300, 420)
        # Bypass caps to GND
        b.add_wire(2300, 260, 2380, 260)
        b.add_wire(2380, 260, 2480, 260)
        b.add_c("C_ref_byp1", 2380, 310, "22 uF", rot=1, tx=16, ty=-20)
        b.add_wire(2380, 260, 2380, 280)
        b.add_gnd(2380, 360)
        b.add_wire(2380, 340, 2380, 360)
        b.add_c("C_ref_byp2", 2480, 310, "100 nF", rot=1, tx=16, ty=-20)
        b.add_wire(2480, 260, 2480, 280)
        b.add_gnd(2480, 360)
        b.add_wire(2480, 340, 2480, 360)
        b.add_text(2090, 145, 9, "#0f766e", "Task 04 ECO: Dual-FB + 22uF||100nF")
    else:
        # Task 01 direct REF_BUF loop
        b.add_wire(1920, 280, 1970, 280)
        b.add_wire(1920, 280, 1920, 360)
        b.add_wire(1920, 360, 2120, 360)
        b.add_wire(2120, 260, 2120, 360)
        b.add_wire(2070, 260, 2120, 260, "REF_BUF", 2075, 236)
        b.add_wire(2120, 260, 2220, 260)

    # =========================================================================
    # ROW 2 (y = 470..1040): MAIN DIFFERENTIAL SIGNAL CHAIN
    # =========================================================================
    # 3. DIFFERENTIAL INPUT STIMULUS
    b.add_box(40, 470, 320, 570, "3. DIFFERENTIAL STIMULUS")
    b.add_vac("Vdm", 90, 730, cfg["Vac_amp"], freq="10 kHz", tx=16, ty=-24)
    b.add_gnd(90, 790)
    b.add_wire(90, 760, 90, 790)
    b.add_wire(90, 600, 90, 700, "DM_SRC", 65, 650)
    b.add_wire(90, 600, 210, 600)
    b.add_wire(90, 700, 90, 860)
    b.add_wire(90, 860, 210, 860)

    b.add_vcvs("Ep", 240, 630, "0.5", tx=-24, ty=36)
    b.add_gnd(210, 690)
    b.add_wire(210, 660, 210, 690)
    b.add_gnd(270, 690)
    b.add_wire(270, 660, 270, 690)

    b.add_vcvs("En", 240, 890, "-0.5", tx=-24, ty=36)
    b.add_gnd(210, 950)
    b.add_wire(210, 920, 210, 950)
    b.add_gnd(270, 950)
    b.add_wire(270, 920, 270, 950)

    # 4. SOURCE IMPEDANCE & INPUT PROTECTION / EMI FILTER
    b.add_box(380, 470, 570, 570, "4. SOURCE Z & PROTECTION / EMI FILTER")
    b.add_wire(270, 600, 430, 600)
    b.add_r("Rs_p", 460, 600, "50 Ohm", rot=0, tx=-24, ty=-42)
    b.add_wire(490, 600, 550, 600, "INP", 510, 580)
    b.add_wire(550, 600, 610, 600)
    b.add_c("C_sh_p", 550, 550, "50 pF", rot=1, tx=14, ty=-20)
    b.add_wire(550, 580, 550, 600)
    b.add_wire(550, 505, 550, 520, "SHLD", 510, 502)
    b.add_r("Rp_p", 640, 600, "10 Ohm", rot=0, tx=-24, ty=-42)
    b.add_wire(670, 600, 730, 600, "INP_F", 690, 580)
    b.add_wire(730, 600, 810, 600)
    b.add_c("C_esd_p", 730, 550, "1.5 pF", rot=1, tx=14, ty=-20)
    b.add_wire(730, 580, 730, 600)
    b.add_gnd(730, 505)
    b.add_wire(730, 505, 730, 520)
    b.add_r("Rbias_p", 810, 550, "1 GOhm", rot=1, tx=14, ty=-20)
    b.add_wire(810, 580, 810, 600)
    b.add_gnd(810, 505)
    b.add_wire(810, 505, 810, 520)

    b.add_wire(270, 860, 430, 860)
    b.add_r("Rs_n", 460, 860, "50 Ohm", rot=0, tx=-24, ty=18)
    b.add_wire(490, 860, 550, 860, "INN", 510, 840)
    b.add_wire(550, 860, 610, 860)
    b.add_c("C_sh_n", 550, 920, "50 pF", rot=1, tx=16, ty=-20)
    b.add_wire(550, 860, 550, 890)
    b.add_wire(550, 950, 550, 975, "SHLD", 525, 980)
    b.add_r("Rp_n", 640, 860, "10 Ohm", rot=0, tx=-24, ty=18)
    b.add_wire(670, 860, 730, 860, "INN_F", 690, 840)
    b.add_wire(730, 860, 810, 860)
    b.add_c("C_esd_n", 730, 920, "1.5 pF", rot=1, tx=16, ty=-20)
    b.add_wire(730, 860, 730, 890)
    b.add_gnd(730, 975)
    b.add_wire(730, 950, 730, 975)
    b.add_r("Rbias_n", 810, 920, "1 GOhm", rot=1, tx=16, ty=-20)
    b.add_wire(810, 860, 810, 890)
    b.add_gnd(810, 975)
    b.add_wire(810, 950, 810, 975)

    # Bridge capacitors clearly separated horizontally
    b.add_wire(810, 600, 850, 600)
    b.add_wire(850, 600, 920, 600)
    b.add_wire(810, 860, 850, 860)
    b.add_wire(850, 860, 920, 860)
    b.add_c("C_tmux", 850, 730, "2.5 pF", rot=1, tx=-68, ty=-20)
    b.add_wire(850, 600, 850, 700)
    b.add_wire(850, 760, 850, 860)
    b.add_c("Cdiff_f", 920, 730, "22 pF", rot=1, tx=-58, ty=-20)
    b.add_wire(920, 600, 920, 700)
    b.add_wire(920, 760, 920, 860)

    # 5. STAGE 1: KELVIN-TAP DIFFERENTIAL INA (U1, U2 OPA211)
    b.add_box(970, 470, 530, 570, "5. STAGE 1: KELVIN-TAP INA (U1, U2 OPA211)")
    b.add_wire(920, 600, 1290, 600)
    b.add_wire(920, 860, 1290, 860)  # Single continuous horizontal wire crossing x=1040 cleanly
    b.add_opamp("U1", 1330, 620, lib_prefix + "OPAx211_wrap.sch", tx=-58, ty=-56)
    b.add_opamp("U2", 1330, 880, lib_prefix + "OPAx211_wrap.sch", tx=-58, ty=-56)

    # Kelvin ladder at x=1090 with labels neatly to the left inside Box 5 (x=985..1075)
    b.add_r("Rtap1", 1090, 670, cfg["Rtap"], rot=1, tx=-104, ty=-20)
    b.add_r("RG3", 1090, 745, cfg["RG3"], rot=1, tx=-104, ty=-20)
    b.add_r("Rtap2", 1090, 820, cfg["Rtap"], rot=1, tx=-104, ty=-20)

    # Top feedback R1a + Kelvin switch R_K_on1
    b.add_r("R1a", 1250, 535, cfg["R1"], rot=0, tx=-26, ty=16)
    b.add_wire(1090, 535, 1220, 535)
    b.add_wire(1090, 535, 1090, 640)
    b.add_wire(1280, 535, 1450, 535)
    b.add_wire(1450, 535, 1450, 620)
    b.add_r("R_K_on1", 1210, 640, "80 mOhm", rot=0, tx=-26, ty=16)
    b.add_wire(1240, 640, 1290, 640)

    # Bottom feedback R1b + Kelvin switch R_K_on2
    b.add_r("R_K_on2", 1210, 900, "80 mOhm", rot=0, tx=-26, ty=16)
    b.add_wire(1240, 900, 1290, 900)
    b.add_r("R1b", 1250, 990, cfg["R1"], rot=0, tx=-26, ty=18)
    b.add_wire(1090, 990, 1220, 990)
    b.add_wire(1280, 990, 1450, 990)
    b.add_wire(1450, 880, 1450, 990)

    if cfg["kelvin_inner"]:
        # G1000 taps between Rtap1/RG3 (y=710) and RG3/Rtap2 (y=780) on exact 10-px grid
        b.add_wire(1090, 700, 1090, 710)
        b.add_wire(1090, 710, 1090, 715)
        b.add_wire(1090, 710, 1140, 710)
        b.add_wire(1140, 640, 1140, 710)
        b.add_wire(1140, 640, 1180, 640)

        b.add_wire(1090, 775, 1090, 780)
        b.add_wire(1090, 780, 1090, 790)
        b.add_wire(1090, 780, 1140, 780)
        b.add_wire(1140, 780, 1140, 900)
        b.add_wire(1140, 900, 1180, 900)

        b.add_wire(1090, 850, 1090, 990)  # Single continuous drop crossing y=860
    else:
        # G10 / G100 tap outside Rtap1/Rtap2 (y=640 and y=900)
        b.add_wire(1090, 700, 1090, 715)
        b.add_wire(1090, 775, 1090, 790)
        b.add_wire(1090, 640, 1180, 640)
        b.add_wire(1090, 850, 1090, 900)
        b.add_wire(1090, 900, 1090, 990)
        b.add_wire(1090, 900, 1180, 900)

    b.add_wire(1390, 620, 1450, 620, "VO1", 1410, 600)
    b.add_wire(1450, 620, 1520, 620)
    b.add_wire(1390, 880, 1450, 880, "VO2", 1410, 860)
    b.add_wire(1450, 880, 1520, 880)

    # 6. STAGE 2: DIFF-TO-SE SUBTRACTOR (U3 OPA211)
    b.add_box(1520, 470, 460, 570, "6. STAGE 2: DIFF-TO-SE SUBTRACTOR (U3 OPA211)")
    b.add_r("Rin2", 1580, 640, cfg["Rin"], rot=0, tx=-24, ty=14)
    b.add_wire(1520, 620, 1540, 620)
    b.add_wire(1540, 620, 1540, 640)
    b.add_wire(1540, 640, 1550, 640)
    b.add_wire(1610, 640, 1630, 640)
    b.add_wire(1630, 640, 1680, 640, "NON3", 1640, 648)
    b.add_wire(1680, 640, 1710, 640)
    b.add_wire(1710, 640, 1730, 640)
    b.add_wire(1730, 640, 1730, 730)
    b.add_wire(1730, 730, 1770, 730)

    # Parallel Cf2 / Rf2 above NON3 -> REF_BUF (bus at y=530, well clear of box title)
    b.add_c("Cf2", 1630, 585, cfg["Cf"], rot=1, tx=-62, ty=-20)
    b.add_r("Rf2", 1710, 585, cfg["Rf"], rot=1, tx=14, ty=-20)
    b.add_wire(1630, 615, 1630, 640)
    b.add_wire(1710, 615, 1710, 640)
    b.add_wire(1630, 535, 1630, 555)
    b.add_wire(1710, 535, 1710, 555)
    b.add_wire(1630, 535, 1710, 535, "REF_BUF", 1645, 514)

    b.add_r("Rin1", 1580, 880, cfg["Rin"], rot=0, tx=-24, ty=16)
    b.add_wire(1520, 880, 1550, 880)
    b.add_wire(1610, 880, 1730, 880, "INV3", 1640, 860)
    b.add_wire(1730, 770, 1730, 880)
    b.add_wire(1730, 770, 1770, 770)

    b.add_opamp("U3", 1810, 750, lib_prefix + "OPAx211_wrap.sch", tx=-54, ty=-56)
    b.add_wire(1870, 750, 1930, 750, "U3_OUT", 1875, 728)

    # Dual feedback around U3
    b.add_c("Cf1", 1810, 880, cfg["Cf"], rot=0, tx=-22, ty=-38)
    b.add_wire(1730, 880, 1780, 880)
    b.add_wire(1840, 880, 1930, 880)
    b.add_wire(1930, 750, 1930, 880)

    b.add_r("Rf1", 1810, 960, cfg["Rf"], rot=0, tx=-24, ty=-38)
    b.add_wire(1730, 880, 1730, 960)
    b.add_wire(1730, 960, 1780, 960)

    # 7. STAGE 3: OUTPUT ISOLATION / BUFFER & LOAD
    if is_optB:
        # Task 04 Option B: Rf1 returns to U3_OUT; U4 OPA828 dual-feedback composite buffer
        b.add_wire(1840, 960, 1930, 960)
        b.add_wire(1930, 880, 1930, 960)
        b.add_box(2000, 470, 600, 570, "7. STAGE 3: OUTPUT BUFFER (U4 OPA828) & LOAD")
        b.add_r("R_u4_pre", 2020, 750, "1.5 kOhm", rot=0, tx=-32, ty=-54)
        b.add_wire(1930, 750, 1990, 750)
        b.add_wire(2050, 750, 2100, 750, "U4_INP", 2065, 726)
        b.add_wire(2100, 750, 2170, 750)
        b.add_c("C_u4_pre", 2100, 830, "22 pF", rot=1, tx=-62, ty=-20)
        b.add_wire(2100, 750, 2100, 800)
        b.add_gnd(2100, 880)
        b.add_wire(2100, 860, 2100, 880)

        b.add_opamp("U4", 2210, 770, lib_prefix + "OPAx828_wrap.sch", tx=-54, ty=-58)
        b.add_wire(2270, 770, 2310, 770, "U4_OUT", 2265, 746)
        b.add_wire(2310, 770, 2340, 770)

        b.add_r("R_out_iso", 2370, 770, "15 Ohm", rot=0, tx=-30, ty=-54)
        b.add_wire(2400, 770, 2430, 770, "VOUT", 2415, 746)
        b.add_wire(2430, 770, 2480, 770)
        b.add_wire(2480, 770, 2550, 770)

        # Dual feedback around U4: C_u4_fb (U4_OUT) at y=900, R_u4_fb (VOUT) at y=980
        b.add_wire(2150, 790, 2170, 790, "U4_INN", 2135, 808)
        b.add_wire(2150, 790, 2150, 900)
        b.add_wire(2150, 900, 2150, 980)
        b.add_c("C_u4_fb", 2220, 900, "22 pF", rot=0, tx=-26, ty=-54)
        b.add_wire(2150, 900, 2190, 900)
        b.add_wire(2250, 900, 2310, 900)
        b.add_wire(2310, 770, 2310, 900)

        b.add_r("R_u4_fb", 2220, 980, "1.5 kOhm", rot=0, tx=-28, ty=-54)
        b.add_wire(2150, 980, 2190, 980)
        b.add_wire(2250, 980, 2430, 980)
        b.add_wire(2430, 770, 2430, 980)

        b.add_r("Rload", 2480, 840, "2 kOhm", rot=1, tx=14, ty=-20)
        b.add_wire(2480, 770, 2480, 810)
        b.add_gnd(2480, 890)
        b.add_wire(2480, 870, 2480, 890)

        b.add_c("Cload", 2550, 840, "50 pF", rot=1, tx=14, ty=-20)
        b.add_wire(2550, 770, 2550, 810)
        b.add_gnd(2550, 890)
        b.add_wire(2550, 870, 2550, 890)
    else:
        # Task 01: Rf1 senses VOUT post-22-Ohm
        b.add_box(2000, 470, 600, 570, "7. STAGE 3: 22 OHM OUTPUT ISOLATION & LOAD")
        b.add_r("R_out_iso", 2090, 750, "22 Ohm", rot=0, tx=-28, ty=-42)
        b.add_wire(1930, 750, 2060, 750)
        b.add_wire(2120, 750, 2170, 750, "VOUT", 2130, 728)
        b.add_wire(2170, 750, 2290, 750)
        b.add_wire(2290, 750, 2420, 750)
        # Rf1 sensing post-22R VOUT
        b.add_wire(1840, 960, 2170, 960)
        b.add_wire(2170, 750, 2170, 960)

        b.add_r("Rload", 2290, 830, "2 kOhm", rot=1, tx=16, ty=-20)
        b.add_wire(2290, 750, 2290, 800)
        b.add_gnd(2290, 890)
        b.add_wire(2290, 860, 2290, 890)

        b.add_c("Cload", 2420, 830, "50 pF", rot=1, tx=16, ty=-20)
        b.add_wire(2420, 750, 2420, 800)
        b.add_gnd(2420, 890)
        b.add_wire(2420, 860, 2420, 890)

    # =========================================================================
    # ROW 3 (y = 1070..1510): ACTIVE GUARD + SIMULATIONS + RESULT PLOTS
    # =========================================================================
    b.add_box(40, 1070, 680, 440, "8. ACTIVE TRIAXIAL GUARD DRIVER (OPA211)")
    b.add_wire(80, 1210, 120, 1210, "VO1", 70, 1190)
    b.add_r("R_sum1", 150, 1210, "10 kOhm", rot=0, tx=-24, ty=-42)
    b.add_wire(80, 1290, 120, 1290, "VO2", 70, 1270)
    b.add_r("R_sum2", 150, 1290, "10 kOhm", rot=0, tx=-24, ty=16)
    b.add_wire(180, 1210, 230, 1210)
    b.add_wire(180, 1290, 230, 1290)
    b.add_wire(230, 1210, 230, 1250)
    b.add_wire(230, 1250, 230, 1290)
    b.add_wire(230, 1250, 270, 1250)
    b.add_wire(270, 1250, 350, 1250)

    b.add_c("C_gbw", 270, 1340, "470 pF", rot=1, tx=-68, ty=-20)
    b.add_wire(270, 1250, 270, 1310)
    b.add_gnd(270, 1390)
    b.add_wire(270, 1370, 270, 1390)

    b.add_opamp("X_GUARD", 390, 1270, lib_prefix + "OPAx211_wrap.sch", tx=-64, ty=-56)
    b.add_r("R_gfb", 390, 1400, "100 Ohm", rot=0, tx=-26, ty=-38)
    b.add_wire(320, 1290, 350, 1290)
    b.add_wire(320, 1290, 320, 1400)
    b.add_wire(320, 1400, 360, 1400)
    b.add_wire(420, 1400, 470, 1400)
    b.add_wire(470, 1270, 470, 1400)

    b.add_r("R_giso", 530, 1270, "47 Ohm", rot=0, tx=-24, ty=-42)
    b.add_wire(450, 1270, 470, 1270)
    b.add_wire(470, 1270, 500, 1270)
    b.add_wire(560, 1270, 640, 1270, "SHLD", 585, 1248)
    b.add_c("C_sh_gnd", 640, 1340, "100 pF", rot=1, tx=16, ty=-20)
    b.add_wire(640, 1270, 640, 1310)
    b.add_gnd(640, 1390)
    b.add_wire(640, 1370, 640, 1390)

    # 9. SIMULATIONS & EQUATIONS (neatly spaced, zero overlap, fast F2 run)
    b.add_box(750, 1070, 620, 440, "9. QUICK QUCS-S SIMULATIONS (PRESS F2 TO RUN)")
    b.add_comp('<.DC DC1 1 780 1120 0 34 0 0 "26.85" 0 "0.001" 0 "1 pA" 0 "1 uV" 0 "no" 0 "150" 0 "no" 0 "none" 0 "CroutLU" 0>')
    b.add_comp('<.AC AC1 1 910 1120 0 34 0 0 "log" 1 "1 Hz" 1 "20 MHz" 1 "180" 1 "no" 0>')
    b.add_comp('<.NOISE NOISE1 1 1060 1120 0 56 0 0 "log" 1 "10 Hz" 1 "1 MHz" 1 "80" 1 "v(VOUT)" 1 "Vdm" 1 "" 0>')
    b.add_comp('<.TR TR1 1 1220 1120 0 61 0 0 "lin" 1 "0" 1 "200 us" 1 "201" 0 "Trapezoidal" 0 "2" 0 "1 ns" 0 "1e-16" 0 "150" 0 "0.001" 0 "1 pA" 0 "1 uV" 0 "26.85" 0 "1e-3" 0 "1e-6" 0 "1" 0 "CroutLU" 0 "no" 0 "yes" 0 "0" 0>')
    b.add_comp('<Eqn Eqn1 1 800 1320 -31 17 0 0 "Gain_dB=dB(VOUT.v/DM_SRC.v)" 1 "Phase_deg=(cph(VOUT.v)-cph(DM_SRC.v))*180/pi" 1 "yes" 0>')
    b.add_comp('<SPICEINIT SPICEINIT1 1 800 1430 -32 18 0 0 "set ngbehavior=psa" 1>')

    # 10. LIVE QUCS-S DIAGRAMS (exact multi-sim Ngspice variable names)
    b.add_box(1390, 1070, 1210, 440, "10. SIMULATION RESULTS (POPULATE ON QUCS-S F2)")
    b.add_text(1425, 1118, 9, "#1e3a8a", "AC Bode: Gain (dB) & Phase (deg)")
    b.add_text(1880, 1118, 9, "#1e3a8a", "Transient VOUT (+/-1 Vpk @ 10 kHz)")
    b.add_text(2245, 1118, 9, "#1e3a8a", "DC Operating Point & Total Noise")
    ymin, ystep, ymax = cfg["gain_db_y"]
    # Diagram coordinates: (x, y) is bottom-left! 115 px gap between Bode & Tran for dual Y labels.
    b.diags.extend([
        f'  <Rect 1425 1470 340 320 3 #c0c0c0 1 10 1 1 1 2e+07 1 {ymin} {ystep} {ymax} 1 -180 45 180 315 0 225 1 0 0 "Frequency (Hz)" "Gain (dB)" "Phase (deg)">',
        '	<"ngspice/ac1.ac.gain_db" #0000ff 0 3 0 0 0>',
        '	<"ngspice/ac1.ac.phase_deg" #ff0000 0 3 0 0 1>',
        "  </Rect>",
        '  <Rect 1880 1470 320 320 3 #c0c0c0 1 00 1 0 0.0001 0.0002 1 -1.2 0.4 1.2 1 -1 1 1 315 0 225 1 0 0 "Time (s)" "VOUT (V)" "">',
        '	<"ngspice/tr1.tran.v(vout)" #0000ff 0 3 0 0 0>',
        "  </Rect>",
        '  <Tab 2245 1470 340 320 3 #c0c0c0 1 00 1 0 1 1 1 0 1 1 1 0 1 10 315 0 225 1 0 0 "" "" "">',
        '	<"ngspice/dc1.v(vout)" #0000ff 0 3 1 0 0>',
        '	<"ngspice/dc1.v(vcc)" #0000ff 0 3 1 0 0>',
        '	<"ngspice/dc1.v(vee)" #0000ff 0 3 1 0 0>',
        '	<"ngspice/dc1.v(ref_buf)" #0000ff 0 3 1 0 0>',
        '	<"ngspice/noise1.inoise_total" #0000ff 0 3 1 0 0>',
        '	<"ngspice/noise1.onoise_total" #0000ff 0 3 1 0 0>',
        "  </Tab>",
    ])

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(b.build_text())
    return out_path


def parse_ascii_raw(path):
    lines = open(path, encoding="latin1").read().splitlines()
    npts = int([l.split(":")[1] for l in lines if l.startswith("No. Points:")][0])
    nvars = int([l.split(":")[1] for l in lines if l.startswith("No. Variables:")][0])
    is_cpx = "complex" in [l for l in lines if l.startswith("Flags:")][0].lower()
    vi = lines.index("Variables:") + 1
    vali = lines.index("Values:") + 1
    vnames = [lines[vi + k].strip().split()[1].lower() for k in range(nvars)]
    data = np.zeros((npts, nvars), dtype=np.complex128 if is_cpx else np.float64)
    p, k = -1, 0
    for ln in lines[vali:]:
        s = ln.strip()
        if not s:
            continue
        parts = s.split()
        if k == 0 and len(parts) >= 2 and parts[0].isdigit():
            p += 1
            vs = parts[1]
        else:
            vs = parts[0]
        data[p, k] = complex(*map(float, vs.split(","))) if is_cpx else float(vs)
        k = (k + 1) % nvars
    return vnames, data


def verify_sch(sch_path, expected_gain, expected_vcc):
    tag = os.path.splitext(os.path.basename(sch_path))[0]
    wdir = os.path.join(SIM_DIR, tag)
    if os.path.exists(wdir):
        shutil.rmtree(wdir)
    os.makedirs(wdir, exist_ok=True)
    shutil.copy(os.path.join(ROOT, ".spiceinit"), os.path.join(wdir, ".spiceinit"))
    cir_path = os.path.join(wdir, f"{tag}.cir")

    r_exp = subprocess.run(
        [QUCS_S, "-n", "--ngspice", "-i", sch_path, "-o", cir_path],
        cwd=ROOT, capture_output=True, text=True, timeout=30
    )
    assert r_exp.returncode == 0 and os.path.exists(cir_path), f"Export failed: {r_exp.stderr}"

    cir_txt = open(cir_path, encoding="utf-8").read()
    # Check floating _net*
    dev_lines = [l.strip() for l in cir_txt.splitlines() if l.strip() and not l.strip().startswith(("*", ".", "+"))]
    net_tokens = []
    for dl in dev_lines:
        parts = dl.split()
        if dl.startswith("X"):
            nodes = parts[1:-1]
        elif dl.startswith(("R", "C", "L", "V")):
            nodes = parts[1:3]
        elif dl.startswith("E"):
            nodes = parts[1:5]
        else:
            nodes = parts[1:]
        net_tokens.extend([t for t in nodes if t.startswith("_net")])
    floating = [n for n in set(net_tokens) if net_tokens.count(n) < 2]
    assert not floating, f"{tag}: Floating _net nodes: {floating}"

    r_sim = subprocess.run([NGSPICE, "-b", cir_path], cwd=wdir, capture_output=True, text=True, timeout=60)
    comb = r_sim.stdout + "\n" + r_sim.stderr
    assert r_sim.returncode == 0 and "error" not in comb.lower() and "aborted" not in comb.lower(), comb[-600:]
    assert "model type mismatch" not in comb.lower(), "PSpice compat mode failed: " + comb[:400]

    # Inspect AC, TR, DC, NOISE results
    vn_ac, ac = parse_ascii_raw(os.path.join(wdir, "spice4qucs.ac1.plot"))
    freq = np.real(ac[:, vn_ac.index("frequency")])
    vout_ac = ac[:, vn_ac.index("v(vout)")]
    dm_ac = ac[:, vn_ac.index("v(dm_src)")]
    gain_mag = np.abs(vout_ac / dm_ac)
    dc_gain = gain_mag[0]
    f3db = freq[np.where(gain_mag <= dc_gain / np.sqrt(2))[0][0]]

    vn_tr, tr = parse_ascii_raw(os.path.join(wdir, "spice4qucs.tr1.plot"))
    vout_tr = np.real(tr[:, vn_tr.index("v(vout)")])

    dc_txt = open(os.path.join(wdir, "spice4qucs.dc1.ngspice.dc.print")).read()
    vcc_m = re.search(r"v\(vcc\)\s*=\s*([0-9eE.+\-]+)", dc_txt)
    vcc_val = float(vcc_m.group(1))
    assert abs(vcc_val - expected_vcc) < 1e-3, f"{tag}: VCC={vcc_val} != {expected_vcc}"
    assert abs(dc_gain - expected_gain) / expected_gain < 0.005, f"{tag}: gain={dc_gain} != {expected_gain}"

    print(
        f"[PASS] {os.path.relpath(sch_path, ROOT)} -> "
        f"VCC={vcc_val:.2f}V, Gain={dc_gain:.4f} V/V, f_-3dB={f3db/1e6:.3f} MHz, "
        f"TR_VOUT=[{vout_tr.min():.3f}, {vout_tr.max():.3f}] V"
    )


def main():
    jobs = [
        ("G10",   "task01_rev1",    os.path.join(P14_SCH, "phase14_rev1_afe_G10.sch"),              10.0,   12.0),
        ("G100",  "task01_rev1",    os.path.join(P14_SCH, "phase14_rev1_afe_G100.sch"),             100.0,  12.0),
        ("G1000", "task01_rev1",    os.path.join(P14_SCH, "phase14_rev1_afe_G1000.sch"),            1000.0, 12.0),
        ("G10",   "task04_optionB", os.path.join(T04_SCH, "phase14_task04_final_optionB_G10.sch"),  10.0,   14.5),
        ("G100",  "task04_optionB", os.path.join(T04_SCH, "phase14_task04_final_optionB_G100.sch"), 100.0,  14.5),
        ("G1000", "task04_optionB", os.path.join(T04_SCH, "phase14_task04_final_optionB_G1000.sch"),1000.0, 14.5),
    ]
    for mode, kind, path, gexp, vexp in jobs:
        build_afe_sch(mode, kind, path)
        verify_sch(path, gexp, vexp)


if __name__ == "__main__":
    main()
