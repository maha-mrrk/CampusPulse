# -*- coding: utf-8 -*-
"""Graphiques du rapport final CampusPulse (données du DW extraites dans final_data.json)."""
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

NAVY = "#12324f"
STEEL = "#2c5f8a"
TEAL = "#2c7a7b"
GREEN = "#2f855a"
GOLD = "#d69e2e"
RED = "#c53030"
GREY = "#718096"
LIGHT = "#e2e8f0"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 8.5,
    "axes.edgecolor": "#cbd5e0",
    "axes.labelcolor": "#2d3748",
    "axes.titlecolor": NAVY,
    "axes.titlesize": 9.5,
    "axes.titleweight": "bold",
    "axes.labelsize": 8.2,
    "xtick.color": "#4a5568",
    "ytick.color": "#4a5568",
    "xtick.labelsize": 7.8,
    "ytick.labelsize": 7.8,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "figure.dpi": 200,
    "savefig.dpi": 200,
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.06,
})


def style_ax(ax, grid_axis="y"):
    ax.grid(axis=grid_axis, color="#e2e8f0", linewidth=0.7, zorder=0)
    ax.set_axisbelow(True)


def chart_evolution(d, out):
    sem = [r for r in d["par_semestre"]]
    labels = [r["CodeSemestre"] for r in sem]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.6, 2.85), gridspec_kw={"width_ratios": [1.25, 1]})
    x = range(len(labels))
    w = 0.26
    # valeurs NULL (S5) remplacées par 0 pour le tracé mais non affichées
    for i, (key, lab, col) in enumerate([("moy_cc", "Moy. CC", STEEL), ("moy_tp", "Moy. TP", GREEN),
                                          ("moy_examen", "Moy. examen", GOLD), ("moy_finale", "Moy. finale module", NAVY)]):
        vals = [r[key] if r[key] is not None else 0 for r in sem]
        pos = [p + (i - 1.5) * w for p in x]
        ax1.bar(pos, vals, width=w * 0.92, color=col, label=lab, zorder=3)
    for i, r in enumerate(sem):
        if r["moy_finale"] is not None:
            ax1.text(i + 1.5 * w, r["moy_finale"] + 0.12, f"{r['moy_finale']:.2f}".replace(".", ","),
                     ha="center", va="bottom", fontsize=6.8, color=NAVY, fontweight="bold")
    ax1.set_xticks(list(x))
    ax1.set_xticklabels([f"{r['CodeSemestre']}\n{r['AnneeUniversitaire']}" for r in sem], fontsize=7.2)
    ax1.set_ylim(0, 16.4)
    ax1.set_ylabel("Note / 20")
    ax1.set_title("Moyennes des notes par semestre (S5 : examen non saisi)")
    ax1.legend(ncol=4, fontsize=6.9, frameon=False, loc="upper center", bbox_to_anchor=(0.5, 1.0), handlelength=1.1,
               columnspacing=0.9)
    style_ax(ax1)
    ax1.text(4.0, 13.1, "S5 : finale n.d.", ha="center", va="bottom", fontsize=6.9, color=GREY, style="italic")
    # panel 2 : taux absence et réussite module (S1-S4)
    taux_abs = [r["taux_absence"] * 100 for r in sem]
    couleurs = [STEEL, STEEL, STEEL, STEEL, "#a0aec0"]
    bars = ax2.bar(x, taux_abs, width=0.55, color=couleurs, zorder=3)
    for i, r in enumerate(sem):
        ax2.text(i, taux_abs[i] + 0.25, f"{taux_abs[i]:.2f} %".replace(".", ","), ha="center", va="bottom",
                 fontsize=7.2, color=NAVY, fontweight="bold")
    ax2.set_xticks(list(x))
    ax2.set_xticklabels(labels)
    ax2.set_ylim(0, 16.5)
    ax2.set_ylabel("Taux d'absence (%)")
    ax2.set_title("Taux d'absence par semestre")
    style_ax(ax2)
    fig.tight_layout(w_pad=2.2)
    fig.savefig(out, facecolor="white")
    plt.close(fig)


def chart_filieres(d, out):
    fil = d["par_filiere"]
    noms = [r["CodeFiliere"] for r in fil]
    x = range(len(fil))
    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(10.6, 2.55))
    moy = [r["moy_finale"] for r in fil]
    cols = [GREEN if r["CodeFiliere"] == "ENER" else (RED if r["CodeFiliere"] == "INDUS" else STEEL) for r in fil]
    ax1.bar(x, moy, width=0.58, color=cols, zorder=3)
    ax1.axhline(11.24, color=GREY, lw=0.9, ls="--", zorder=4)
    ax1.text(-0.38, 12.42, "--- moyenne globale : 11,24", ha="left", va="top", fontsize=6.6, color=GREY)
    for i, v in enumerate(moy):
        ax1.text(i, v + 0.08, f"{v:.2f}".replace(".", ","), ha="center", va="bottom", fontsize=7.4, color=NAVY,
                 fontweight="bold")
    ax1.set_xticks(list(x))
    ax1.set_xticklabels(noms)
    ax1.set_ylim(9.5, 12.6)
    ax1.set_ylabel("Note / 20")
    ax1.set_title("Moyenne finale par filière")
    style_ax(ax1)
    reu = [r["taux_reussite"] for r in fil]
    ax2.bar(x, reu, width=0.58, color=[STEEL, STEEL, STEEL, STEEL], zorder=3)
    for i, v in enumerate(reu):
        ax2.text(i, v + 0.9, f"{v:.2f} %".replace(".", ","), ha="center", va="bottom", fontsize=7.2, color=NAVY,
                 fontweight="bold")
    ax2.set_xticks(list(x))
    ax2.set_xticklabels(noms)
    ax2.set_ylim(0, 58)
    ax2.set_ylabel("Taux de réussite module (%)")
    ax2.set_title("Taux de réussite par module (finale ≥ 12)")
    style_ax(ax2)
    ab = [r["taux_absence"] * 100 for r in fil]
    ax3.bar(x, ab, width=0.58, color=[GREEN, RED, GOLD, STEEL], zorder=3)
    for i, v in enumerate(ab):
        ax3.text(i, v + 0.18, f"{v:.2f} %".replace(".", ","), ha="center", va="bottom", fontsize=7.2, color=NAVY,
                 fontweight="bold")
    ax3.set_xticks(list(x))
    ax3.set_xticklabels(noms)
    ax3.set_ylim(0, 15.8)
    ax3.set_ylabel("Taux d'absence (%)")
    ax3.set_title("Taux d'absence par filière")
    style_ax(ax3)
    fig.tight_layout(w_pad=1.8)
    fig.savefig(out, facecolor="white")
    plt.close(fig)


def chart_ml(d, out):
    modeles = ["Baseline", "DecisionTree", "RandomForest", "LogisticReg."]
    acc = [0.5958, 0.9333, 0.9333, 0.9333]
    f1a = [0.0, 0.9175, 0.9158, 0.9167]
    f1n = [0.7467, 0.9441, 0.9448, 0.9444]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.6, 2.75), gridspec_kw={"width_ratios": [1.35, 1]})
    x = range(len(modeles))
    w = 0.25
    for i, (vals, lab, col) in enumerate([(acc, "Accuracy", NAVY), (f1a, "F1 Admis", GREEN), (f1n, "F1 Non admis", GOLD)]):
        pos = [p + (i - 1) * w for p in x]
        ax1.bar(pos, vals, width=w * 0.92, color=col, label=lab, zorder=3)
        for p, v in zip(pos, vals):
            ax1.text(p, v + 0.015, f"{v:.2f}".replace(".", ","), ha="center", va="bottom", fontsize=6.4, color="#2d3748")
    ax1.set_xticks(list(x))
    ax1.set_xticklabels(modeles)
    ax1.set_ylim(0, 1.19)
    ax1.set_ylabel("Score (test temporel S4)")
    ax1.set_title("Comparaison des modèles — train S1–S3, test S4 (n = 240)")
    ax1.legend(ncol=3, fontsize=7, frameon=False, loc="upper center", bbox_to_anchor=(0.5, 1.0))
    style_ax(ax1)
    # matrice de confusion
    mat = [[137, 6], [10, 87]]  # lignes: réel Non admis, Admis ; colonnes: préd Non admis, Admis
    labels = [["TN = 137", "FP = 6"], ["FN = 10", "TP = 87"]]
    parts = [["57,1 % de l'effectif", "2,5 % de l'effectif"], ["4,2 % de l'effectif", "36,3 % de l'effectif"]]
    colors = [[GREEN, "#f6ad55"], ["#f6ad55", GREEN]]
    for i in range(2):
        for j in range(2):
            ax2.add_patch(FancyBboxPatch((j + 0.04, 1 - i + 0.04), 0.92, 0.92, boxstyle="round,pad=0,rounding_size=0.04",
                                         facecolor=colors[i][j], edgecolor="white", linewidth=1.2,
                                         alpha=0.92 if i == j else 0.85))
            ax2.text(j + 0.5, 1 - i + 0.58, labels[i][j], ha="center", va="center", fontsize=12, color="white",
                     fontweight="bold")
            ax2.text(j + 0.5, 1 - i + 0.30, parts[i][j], ha="center", va="center", fontsize=7.0,
                     color="white")
    ax2.set_xlim(0, 2)
    ax2.set_ylim(0, 2)
    ax2.set_xticks([0.5, 1.5])
    ax2.set_xticklabels(["Prédit Non admis", "Prédit Admis"], fontsize=7.6)
    ax2.set_yticks([0.5, 1.5])
    ax2.set_yticklabels(["Réel Admis", "Réel Non admis"], fontsize=7.6)
    ax2.tick_params(length=0)
    for s in ax2.spines.values():
        s.set_visible(False)
    ax2.set_title("Matrice de confusion — RandomForest, test S4")
    fig.tight_layout(w_pad=2.0)
    fig.savefig(out, facecolor="white")
    plt.close(fig)


def chart_pred(d, out):
    pf = d["pred_par_filiere"]
    hist = d["pred_hist_conf"]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.6, 2.65), gridspec_kw={"width_ratios": [1.15, 1]})
    codes = [r["CodeFiliere"] for r in pf]
    admis = [r["admis"] for r in pf]
    non = [r["non_admis"] for r in pf]
    x = range(len(pf))
    ax1.bar(x, admis, width=0.55, color=GREEN, label="Admis", zorder=3)
    ax1.bar(x, non, width=0.55, bottom=admis, color="#cbd5e0", label="Non admis", zorder=3)
    for i, r in enumerate(pf):
        ax1.text(i, 60 + 1.6, f"{r['taux_admis_predit']:.1f} % admis".replace(".", ","), ha="center", va="bottom",
                 fontsize=7.2, color=NAVY, fontweight="bold")
        ax1.text(i, r["admis"] / 2, str(r["admis"]), ha="center", va="center", fontsize=8, color="white",
                 fontweight="bold")
        ax1.text(i, r["admis"] + r["non_admis"] / 2, str(r["non_admis"]), ha="center", va="center", fontsize=8,
                 color="#2d3748", fontweight="bold")
    ax1.set_xticks(list(x))
    ax1.set_xticklabels(codes)
    ax1.set_ylim(0, 90)
    ax1.set_ylabel("Nombre d'inscriptions S5 (n = 60 / filière)")
    ax1.set_title("Prédictions S5 (240 inscriptions) par filière")
    ax1.legend(ncol=2, fontsize=7, frameon=False, loc="upper center", bbox_to_anchor=(0.5, 1.0))
    style_ax(ax1)
    tranches = ["< 0,60", "0,60–0,70", "0,70–0,80", "0,80–0,90", "≥ 0,90"]
    vals = [12, 17, 21, 38, 152]
    cols = ["#c53030", "#dd6b20", GOLD, STEEL, GREEN]
    bars = ax2.bar(tranches, vals, width=0.62, color=cols, zorder=3)
    for i, v in enumerate(vals):
        ax2.text(i, v + 2.5, f"{v}", ha="center", va="bottom", fontsize=7.6, color=NAVY, fontweight="bold")
    ax2.set_ylim(0, 178)
    ax2.set_ylabel("Nombre d'inscriptions")
    ax2.set_title("Distribution du score de confiance (S5)")
    ax2.tick_params(axis="x", labelsize=7)
    style_ax(ax2)
    fig.tight_layout(w_pad=2.0)
    fig.savefig(out, facecolor="white")
    plt.close(fig)


def main():
    data_path = sys.argv[1] if len(sys.argv) > 1 else r"C:\Users\HP\AppData\Local\Temp\opencode\cpdata\final_data.json"
    out_dir = sys.argv[2] if len(sys.argv) > 2 else r"C:\CampusPulse\08_Rapport\figures"
    os.makedirs(out_dir, exist_ok=True)
    d = json.load(open(data_path, encoding="utf-8"))
    chart_evolution(d, os.path.join(out_dir, "fig_evolution.png"))
    chart_filieres(d, os.path.join(out_dir, "fig_filieres.png"))
    chart_ml(d, os.path.join(out_dir, "fig_ml.png"))
    chart_pred(d, os.path.join(out_dir, "fig_pred.png"))
    for f in ["fig_evolution.png", "fig_filieres.png", "fig_ml.png", "fig_pred.png"]:
        print("OK", f, os.path.getsize(os.path.join(out_dir, f)))


if __name__ == "__main__":
    main()
