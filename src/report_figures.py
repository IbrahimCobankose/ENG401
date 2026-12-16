"""
ENG401 - Figures 1-3 and 6 of the interim report (sensor layout, sample time series, data flow)

Usage :  python src/report_figures.py            # Turkish labels  -> figures/
         python src/report_figures.py --lang en  # English labels  -> figures/en/
Output:  figures/figure1.png  plan view of the Rt345 accelerometers (positions from the h5 file)
         figures/figure2.png  classified Rt345 record: Baseline 1, Test 1, z direction, A21
         figures/figure3.png  first hourly block of the classified SDOF files D1.csv and D2_1.csv
         figures/figure6.png  data flow between the scripts (inputs, processing, outputs)

Inputs are the classified CSV files (run rt345_classify.py and sdof_classify.py first) and the
Rt345 h5 file (sensor positions only).

Required packages:  pip install h5py numpy pandas matplotlib
"""
import argparse
from pathlib import Path

import h5py
import matplotlib
from matplotlib.patches import FancyBboxPatch

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

PROJECT = Path(__file__).resolve().parents[1]
RT345_H5 = PROJECT / "dataset" / "Rt345Bridge.h5.v2" / "Rt345Bridge.h5"
RT345_CSV = PROJECT / "Rt345Bridge.h5"
SDOF_CSV = PROJECT / "SDOF"
TARGET = PROJECT / "figures"

SENSORS = [f"A{i:02d}" for i in range(1, 31)]
FS_RT345, FS_SDOF, N_SAMPLES = 128, 100, 18000
BLUE, ORANGE = "#2f5bd3", "#e06a2c"

LABELS = {
    "tr": {"x_bridge": "X – köprü boyu (m)", "y_lateral": "Y – enine (m)", "acc": "İvme (m/s²)",
           "time128": "Zaman (s) = satır no / 128", "time100": "Zaman (s) = satır no / 100",
           "block": "{name}.csv – ilk blok (satır 1–{n})",
           "cols": ("Girdi", "İşlem", "Çıktı"),
           "rt345_in": "30 sensör, y ve z, 25 test", "sdof_in": "saatlik kayıtlar, senaryo klasörleri",
           "modes": "Mod şekli dosyaları", "modes_sub": "xlsx, 30 sensör × 8 mod",
           "rt345_proc": "HDF5 okuma, matris, CSV", "sdof_proc": "sıralama, parçalı yazma",
           "rt345_out": "Test/yön bazlı CSV", "sdof_out": "Senaryo bazlı CSV", "vis": "3B görselleştirme",
           "oma": "Modal analiz", "civil": "İnşaat Mühendisliği", "positions": "sensör konumları"},
    "en": {"x_bridge": "X – along the bridge (m)", "y_lateral": "Y – lateral (m)", "acc": "Acceleration (m/s²)",
           "time128": "Time (s) = row no. / 128", "time100": "Time (s) = row no. / 100",
           "block": "{name}.csv – first block (rows 1–{n})",
           "cols": ("Input", "Processing", "Output"),
           "rt345_in": "30 sensors, y and z, 25 tests", "sdof_in": "hourly records, scenario folders",
           "modes": "Mode shape files", "modes_sub": "xlsx, 30 sensors × 8 modes",
           "rt345_proc": "HDF5 reading, matrix, CSV", "sdof_proc": "ordering, chunked writing",
           "rt345_out": "CSV per test/direction", "sdof_out": "CSV per scenario", "vis": "3D visualization",
           "oma": "Modal analysis", "civil": "Civil Engineering", "positions": "sensor positions"},
}
L = LABELS["tr"]

plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "DejaVu Serif"],
                     "mathtext.fontset": "stix", "font.size": 11, "axes.grid": True,
                     "grid.color": "#dddddd", "grid.linewidth": 0.6, "savefig.dpi": 200})


def figure1():
    with h5py.File(RT345_H5, "r") as f:
        T = f["baseline_1/acceleration/test_1"]
        P = {s: np.ravel(T[s].attrs["position"]) for s in SENSORS}
    fig, ax = plt.subplots(figsize=(5.32, 4.79))
    for line in range(5):  # A01-A06, A07-A12, ... one longitudinal line per stringer
        names = SENSORS[6 * line:6 * line + 6]
        ax.plot([P[s][0] for s in names], [P[s][1] for s in names], color="#999999", lw=1, zorder=1)
    for s in SENSORS:
        ax.scatter(P[s][0], P[s][1], s=55, color="#222222", zorder=2)
        ax.annotate(s, (P[s][0], P[s][1]), xytext=(0, 7), textcoords="offset points",
                    ha="center", fontsize=9)
    ax.set_xlim(0.8, 12.9)
    ax.set_ylim(-1, 9.6)
    ax.set_xlabel(L["x_bridge"])
    ax.set_ylabel(L["y_lateral"])
    fig.tight_layout()
    fig.savefig(TARGET / "figure1.png")


def figure2():
    path = RT345_CSV / "Undamaged" / "baseline_1" / "test_1" / "undamaged_baseline1_test1_z.csv"
    a21 = pd.read_csv(path, header=None)[SENSORS.index("A21")].to_numpy()
    t = np.arange(a21.size) / FS_RT345
    fig, ax = plt.subplots(figsize=(8, 2.8))
    ax.plot(t, a21, color=BLUE, lw=0.6)
    ax.set_xlim(0, t[-1])
    ax.set_xlabel(L["time128"])
    ax.set_ylabel(L["acc"])
    fig.tight_layout()
    fig.savefig(TARGET / "figure2.png")


def figure3():
    fig, axes = plt.subplots(2, 1, figsize=(8, 4.2), sharex=True)
    for ax, name, color in zip(axes, ("D1", "D2_1"), (BLUE, ORANGE)):
        x = pd.read_csv(SDOF_CSV / f"{name}.csv", header=None, nrows=N_SAMPLES)[0].to_numpy()
        ax.plot(np.arange(x.size) / FS_SDOF, x, color=color, lw=0.5)
        ax.set_title(L["block"].format(name=name, n=N_SAMPLES), fontsize=11)
        ax.set_ylabel(L["acc"])
    axes[-1].set_xlim(0, N_SAMPLES / FS_SDOF)
    axes[-1].set_xlabel(L["time100"])
    fig.tight_layout()
    fig.savefig(TARGET / "figure3.png")


def figure6():
    """Data flow diagram; layout in pixel coordinates of a 1683 x 1179 canvas (y downwards)."""
    W, H = 1683, 1179
    fig = plt.figure(figsize=(W / 200, H / 200))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(H, 0)
    ax.axis("off")
    styles = {"in": ("#3462d0", "#eef2fb"), "proc": ("#e0682b", "#fcefe7"),
              "out": ("#2e9b5a", "#eaf5ec"), "civil": ("#7a7d83", "#f2f2f2")}
    mono = "DejaVu Sans Mono"

    def box(x0, y0, x1, y1, kind, title, sub, title_mono=False, sub_mono=False, dashed=False):
        edge, face = styles[kind]
        ax.add_patch(FancyBboxPatch((x0, y0), x1 - x0, y1 - y0, boxstyle="round,pad=0,rounding_size=14",
                                    lw=2.2, ec=edge, fc=face, ls=(0, (4, 3)) if dashed else "-"))
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        two_lines = "\n" in sub
        ax.text(cx, cy - (36 if two_lines else 22), title, ha="center", va="center",
                fontsize=10 if title_mono else 11, fontweight="bold", family=mono if title_mono else None)
        ax.text(cx, cy + (22 if two_lines else 26), sub, ha="center", va="center", color="#444444",
                fontsize=8 if sub_mono else 9, family=mono if sub_mono else None, linespacing=1.4)

    def arrow(points, color="#4a4d55", dashed=False, lw=2.2):
        for (xa, ya), (xb, yb) in zip(points[:-2], points[1:-1]):
            ax.plot([xa, xb], [ya, yb], color=color, lw=lw, ls=(0, (5, 4)) if dashed else "-")
        ax.annotate("", xy=points[-1], xytext=points[-2],
                    arrowprops=dict(arrowstyle="-|>", color=color, lw=lw, mutation_scale=18,
                                    linestyle=(0, (5, 4)) if dashed else "-", shrinkA=0, shrinkB=0))

    for x, label in zip((222, 795, 1355), L["cols"]):
        ax.text(x, 40, label, ha="center", va="center", fontsize=12.5, fontweight="bold")
    rows = (135, 298), (409, 572), (773, 937)
    xin, xpr, xout = (30, 413), (603, 987), (1160, 1560)
    box(*xin[:1], rows[0][0], xin[1], rows[0][1], "in", "Rt345 HDF5", L["rt345_in"])
    box(*xin[:1], rows[1][0], xin[1], rows[1][1], "in", "SDOF HDF5", L["sdof_in"])
    box(*xin[:1], rows[2][0], xin[1], rows[2][1], "in", L["modes"], L["modes_sub"])
    box(*xpr[:1], rows[0][0], xpr[1], rows[0][1], "proc", "rt345_classify.py", L["rt345_proc"], title_mono=True)
    box(*xpr[:1], rows[1][0], xpr[1], rows[1][1], "proc", "sdof_classify.py", L["sdof_proc"], title_mono=True)
    box(*xpr[:1], rows[2][0], xpr[1], rows[2][1], "proc", "bridge_3d.py", "+ bridge_3d_template.html", title_mono=True)
    box(*xout[:1], rows[0][0], xout[1], rows[0][1], "out", L["rt345_out"],
        "Rt345Bridge.h5/\n{Undamaged, Damaged}/", sub_mono=True)
    box(*xout[:1], rows[1][0], xout[1], rows[1][1], "out", L["sdof_out"], "SDOF/D1.csv … D5.csv", sub_mono=True)
    box(*xout[:1], rows[2][0], xout[1], rows[2][1], "out", L["vis"], "bridge_modes_3d.html", sub_mono=True)
    box(603, 1017, 987, 1142, "civil", L["oma"], L["civil"], dashed=True)
    for (y0, y1) in rows:
        ym = (y0 + y1) / 2
        arrow([(421, ym), (592, ym)])
        arrow([(995, ym), (1150, ym)])
    # sensor positions: Rt345 HDF5 -> bridge_3d.py
    arrow([(417, 255), (500, 255), (500, 718), (795, 718), (795, 762)], color="#3462d0", dashed=True)
    ax.text(484, 648, L["positions"], ha="right", va="center", fontsize=9, color="#3462d0")
    # Rt345 CSV -> modal analysis -> mode shape files
    arrow([(1565, 216), (1617, 216), (1617, 1079), (998, 1079)], color="#7a7d83", dashed=True)
    arrow([(603, 1079), (222, 1079), (222, 948)], color="#7a7d83", dashed=True)
    fig.savefig(TARGET / "figure6.png", dpi=200)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", choices=sorted(LABELS), default="tr", help="language of the figure labels")
    a = ap.parse_args()
    L = LABELS[a.lang]
    if a.lang != "tr":
        TARGET = TARGET / a.lang
    TARGET.mkdir(parents=True, exist_ok=True)
    for make in (figure1, figure2, figure3, figure6):
        make()
        print(f"{make.__name__}.png written", flush=True)
    print(f"-> {TARGET.relative_to(PROJECT)}")
