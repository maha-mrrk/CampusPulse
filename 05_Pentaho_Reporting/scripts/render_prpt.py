# -*- coding: utf-8 -*-
"""Rendu headless des .prpt en PDF avec le moteur Pentaho Reporting (PrdRender)."""
import os, subprocess, sys

JAVA = r"D:\Java\bin\java.exe"
RENDER_DIR = r"C:\Users\HP\AppData\Local\Temp\opencode\prd_render"
CP = RENDER_DIR + r";D:\Pentaho\report-designer\lib\*;D:\Pentaho\report-designer\drivers\*"


def render(prpt, pdf, params=None):
    cmd = [JAVA, "-Djava.library.path=D:\\Pentaho\\data-integration\\libswt\\win64", "-Djava.awt.headless=true",
           "-cp", CP, "PrdRender", prpt, pdf] + list(params or [])
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
    print("STDOUT:", r.stdout[-1500:])
    if r.returncode != 0:
        print("STDERR:", r.stderr[-3000:])
    return r.returncode


if __name__ == "__main__":
    prpt, pdf = sys.argv[1], sys.argv[2]
    extra = sys.argv[3:]
    rc = render(prpt, pdf, extra)
    print("RC", rc, "SIZE", os.path.getsize(pdf) if os.path.exists(pdf) else None)
    sys.exit(rc)
