"""
Patch locally downloaded TI PSpice op-amp macromodels inside vendor_local/ for
accurate ngspice-46 noise simulation (replaces T_ABS=-273.15 with NOISY=0 on R_NOISELESS).
"""
import os
import re

VDIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor_local")


def main():
    if not os.path.isdir(VDIR):
        raise SystemExit(f"Directory not found: {VDIR}\nFollow VENDOR_MODELS_SETUP.md first.")
    patched = 0
    for fn in sorted(os.listdir(VDIR)):
        if not fn.upper().endswith(".LIB"):
            continue
        fp = os.path.join(VDIR, fn)
        txt = open(fp, encoding="utf-8", errors="ignore").read()
        new_txt = re.sub(r"T_ABS\s*=\s*-273\.15", "NOISY=0", txt, flags=re.IGNORECASE)
        if new_txt != txt:
            open(fp, "w", encoding="utf-8", newline="\n").write(new_txt)
            print(f"Patched R_NOISELESS for ngspice: {fn}")
            patched += 1
        else:
            print(f"Already clean or no T_ABS found: {fn}")
    print(f"Done. Patched {patched} file(s).")


if __name__ == "__main__":
    main()
