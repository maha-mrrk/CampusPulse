# -*- coding: utf-8 -*-
"""Assemble le rapport final CampusPulse : fragments HTML + CSS -> PDF Chrome -> pagination fpdf2/pypdf.

Usage : python -X utf8 assemble.py [--no-stamp]
Sortie :
    C:/CampusPulse/08_Rapport/Rapport_Final_CampusPulse.pdf
    C:/CampusPulse/08_Rapport/apercus/page_XX.png
"""
from __future__ import annotations

import glob
import io
import os
import shutil
import subprocess
import sys
import time

import pymupdf
from fpdf import FPDF
from pypdf import PdfReader, PdfWriter

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(HERE, "build")
ROOT = r"C:\CampusPulse"
OUT_DIR = os.path.join(ROOT, "08_Rapport")
OUT_PDF = os.path.join(OUT_DIR, "Rapport_Final_CampusPulse.pdf")
RAW_PDF = os.path.join(BUILD, "rapport_chrome.pdf")
HTML = os.path.join(BUILD, "rapport.html")
APERCUS = os.path.join(OUT_DIR, "apercus")
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
PROFILE = os.path.join(BUILD, "chrome_profile")

FOOTER_LEFT = "CampusPulse \u00b7 Rapport Final BI & Data Mining \u00b7 ENSA F\u00e8s \u00b7 Donn\u00e9es fictives"


def assemble_html() -> str:
    css = open(os.path.join(HERE, "style.css"), encoding="utf-8").read()
    frags = sorted(glob.glob(os.path.join(HERE, "frag_*.html")))
    body = "\n".join(open(f, encoding="utf-8").read() for f in frags)
    html = (
        "<!DOCTYPE html>\n<html lang=\"fr\">\n<head>\n<meta charset=\"utf-8\">\n"
        "<title>CampusPulse - Rapport Final</title>\n<style>\n" + css + "\n</style>\n</head>\n<body>\n"
        + body + "\n</body>\n</html>\n"
    )
    open(HTML, "w", encoding="utf-8", newline="\n").write(html)
    return html


def print_pdf():
    if os.path.exists(PROFILE):
        shutil.rmtree(PROFILE, ignore_errors=True)
    os.makedirs(PROFILE, exist_ok=True)
    if os.path.exists(RAW_PDF):
        os.remove(RAW_PDF)
    url = "file:///" + HTML.replace("\\", "/")
    cmd = [
        CHROME, "--headless=new", "--disable-gpu", "--no-sandbox",
        "--no-pdf-header-footer",
        f"--user-data-dir={PROFILE}", f"--print-to-pdf={RAW_PDF}", url,
    ]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    # Chrome peut rendre la main avant la fin de l'ecriture : attendre le fichier
    deadline = time.time() + 60
    last = -1
    stable = 0
    while time.time() < deadline:
        if os.path.exists(RAW_PDF):
            sz = os.path.getsize(RAW_PDF)
            if sz > 0 and sz == last:
                stable += 1
                if stable >= 2:
                    break
            else:
                stable = 0
            last = sz
        time.sleep(0.5)
    if not os.path.exists(RAW_PDF) or os.path.getsize(RAW_PDF) == 0:
        print("STDOUT:", r.stdout[-2000:])
        print("STDERR:", r.stderr[-2000:])
        raise SystemExit("Chrome n'a pas produit le PDF")
    return r


def stamp_pdf():
    reader = PdfReader(RAW_PDF)
    n = len(reader.pages)
    w = PdfWriter(clone_from=RAW_PDF)
    for i in range(1, n):
        ov = FPDF(unit="mm", format="A4")
        ov.set_auto_page_break(False)
        ov.add_page()
        ov.set_draw_color(190, 202, 214)
        ov.set_line_width(0.25)
        ov.line(13, 283.2, 197, 283.2)
        ov.set_font("Helvetica", "", 7.2)
        ov.set_text_color(105, 118, 135)
        ov.set_xy(13, 284.6)
        ov.cell(0, 4, FOOTER_LEFT)
        ov.set_xy(150, 284.6)
        ov.cell(47, 4, f"Page {i + 1} / {n}", align="R")
        overlay = PdfReader(io.BytesIO(bytes(ov.output())))
        w.pages[i].merge_page(overlay.pages[0])
    w.add_metadata({
        "/Title": "CampusPulse - Rapport Final BI & Data Mining",
        "/Author": "ENSA Fes - Projet Fin d'Element CampusPulse",
        "/Subject": "Business Intelligence et Data Mining - donnees fictives",
        "/Creator": "CampusPulse (HTML/CSS + Chrome headless + fpdf2/pypdf)",
    })
    with open(OUT_PDF, "wb") as fh:
        w.write(fh)
    return n


def previews(n: int):
    os.makedirs(APERCUS, exist_ok=True)
    for old in glob.glob(os.path.join(APERCUS, "page_*.png")):
        os.remove(old)
    doc = pymupdf.open(OUT_PDF)
    for i, page in enumerate(doc):
        pix = page.get_pixmap(dpi=110)
        pix.save(os.path.join(APERCUS, f"page_{i + 1:02d}.png"))
    print(f"PDF final : {OUT_PDF} ({os.path.getsize(OUT_PDF)} octets, {n} pages)")
    for i, page in enumerate(doc):
        txt = page.get_text().replace("\n", " | ")
        print(f"  p{i + 1:02d}: {txt[:150]}")
    doc.close()


def main():
    os.makedirs(BUILD, exist_ok=True)
    os.makedirs(OUT_DIR, exist_ok=True)
    assemble_html()
    t0 = time.time()
    r = print_pdf()
    raw_n = len(PdfReader(RAW_PDF).pages)
    print(f"Chrome : {raw_n} pages en {time.time() - t0:.1f}s")
    if "--no-stamp" in sys.argv:
        shutil.copyfile(RAW_PDF, OUT_PDF)
        n = raw_n
    else:
        n = stamp_pdf()
    previews(n)


if __name__ == "__main__":
    main()
