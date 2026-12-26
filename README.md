# ENG401 – Uncertainty-Aware Structural Anomaly Detection Using Open Vibration Data

This repository contains the software developed within the ENG401 interdisciplinary project
(Civil Engineering and Computer Engineering). The aim of the project is to learn the normal
dynamic behaviour of a structure from healthy vibration records and to evaluate new records as
**normal, uncertain or anomalous**.

The current phase covers:

1. **Data classification** – converting the acceleration records of two open datasets into a common
   CSV layout (rows = time samples, columns = sensors).
2. **3D visualization** – an interactive page that displays the undamaged mode shapes of the
   Route 345 bridge at the sensor locations.

## Datasets

The datasets are not stored in this repository. Download them and place them as shown below.

| Dataset | Source | Expected location |
|---|---|---|
| Route 345 Bridge (version 2) | Whelan, Gangone, Janoyan – [doi:10.5281/zenodo.15497673](https://doi.org/10.5281/zenodo.15497673) | `dataset/Rt345Bridge.h5.v2/Rt345Bridge.h5` |
| SDOF SHM benchmark | Marafini – [doi:10.5281/zenodo.17900302](https://doi.org/10.5281/zenodo.17900302) | `dataset/output/output/` (contents of `output.rar`) |

## Installation

Python 3.12 is used.

```bash
pip install -r requirements.txt
```

## Usage

All scripts are run from the project root.

### Route 345 classification

```bash
python src/rt345_classify.py
```

Writes one CSV file per test and direction:

```
Rt345Bridge.h5/
├── Undamaged/baseline_1/test_1/undamaged_baseline1_test1_y.csv
│                              /undamaged_baseline1_test1_z.csv
│   …
└── Damaged/damage_1/test_1/damaged_damage1_test1_y.csv
    …
```

Each file has no header row and no time column: 30 columns are the sensors A01–A30 in this order,
row *i* corresponds to *t = i / 128* s.

### SDOF classification

```bash
python src/sdof_classify.py                 # all scenarios
python src/sdof_classify.py D1 D2_1         # selected scenarios
python src/sdof_classify.py D1 --limit 5    # trial run: first 5 hours of each scenario
```

Writes one single-column CSV file per scenario (`SDOF/D1.csv`, `SDOF/D2_1.csv`, …, `SDOF/D5.csv`).
The hourly records (18 000 samples, 3 min at 100 Hz) are appended in time order: row *r* belongs to
record *r div 18000* at *t = (r mod 18000) / 100* s. The sensor-fault scenario D4 is not included.

### 3D visualization of mode shapes

```bash
python src/bridge_3d.py
```

Reads the mode shape files (`2.Aşama/Hasarsız Modlar_son/…`, not included in this repository) and the
sensor positions from the Route 345 dataset, and writes `2.Aşama/bridge_modes_3d.html`.
The page can be opened directly in a browser (an internet connection is needed to load three.js). It is not
included in the repository because it embeds the mode shape values; the same mode shapes are part of the
password protected phase 5 page (`docs/index.html`).

### Results page (phase 5)

```bash
python src/modal_page.py
```

Writes `5.Aşama/modal_page.html` (the final pages of phases 3 and 4 are not changed), a single page (Turkish / English interface, switched with TR / EN) built from the files of the Civil Engineering team
(`2.Aşama/…`, `3.Aşama/…`, not included in this repository) and the sensor positions of the Route 345 dataset:

- **3B Köprü**, with four views:
  - *Mod şekli:* the mode shapes of Baseline 1–2 and Damage 1–6 (every test, modes 1–8, y and z together) at the sensor
    positions, with the frequency of the selected mode taken from the MAC table.
  - *Saydam model, Yapısal bileşenler, Teknik çizim:* the structure of the north span as a transparent model (selected
    mode, damage location and removed bolts), an exploded view with a component list, and a dimensioned drawing.
    Dimensions and damage locations are from the paper of the data set (Whelan, Gangone & Janoyan 2025, *J. Bridge Eng.*
    30(7), 04725001, Figs. 2, 3 and 5); values that are not in the paper are marked "temsili" (representative).
    Each view can be saved as a PNG; the drawing also has a white background for reports.
- **MAC tabloları:** for each state and direction the matched modes, test frequencies and MAC values between tests, the
  mean, standard deviation (n−1) and coefficient of variation of each mode's test frequencies, a frequency scatter, a MAC
  graph, an overview of all states, a comparison of the frequencies of two states on a shared axis (no mode
  matching) and a 3D MAC bar graph. Except for these statistics, the values are shown as given.
- **Anomali tespiti:** the results of the three anomaly models (PCA–Mahalanobis, One-Class SVM, Isolation Forest) and the
  three-level decision (normal / uncertain / anomalous) on the SDOF and Route 345 data, with the method and its limits.
  The data are read from the tables that the `sdof_*.py` and `rt345_*.py` scripts write to `5.Aşama/`.
- **Veri yükle:** change a MAC table by editing cells or uploading a CSV/xlsx file in the same layout (header row
  `Mod, Test_1…, MAC_i_j…`, described on the page); changes are kept only in the browser (localStorage) and can be
  downloaded as CSV.

The tables and CSV upload work offline;
the 3D views (three.js) and xlsx upload (SheetJS) load their libraries from a CDN.

### Publishing the page (GitHub Pages, password protected)

```bash
python src/modal_page.py
node src/encrypt_page.mjs
```

The second command encrypts the phase 5 page (`5.Aşama/modal_page.html`). It asks for a password (at least 10 characters; or set `PAGE_PASSWORD`) and writes `docs/index.html`:
a login form plus the page encrypted with AES-256-GCM (key from PBKDF2-SHA256, 600 000 iterations). The data cannot be
read from the published file without the password; the password is not stored anywhere. Commit `docs/index.html` and
enable GitHub Pages with *Settings → Pages → Deploy from a branch → main / docs*. The page only opens over https
(or localhost), because the browser's Web Crypto API is not available elsewhere. The unencrypted page
(`5.Aşama/modal_page.html`) is not committed.

### Report figures

```bash
python src/report_figures.py
```

Writes Figures 1–3 and 6 of the interim report to `figures/`: the plan view of the Route 345 accelerometers
(positions from the h5 file) and sample time series read from the classified CSV files
(run the two classification scripts first) and the data flow diagram between the scripts.

Note: to get values bit-identical to the source, read the Route 345 CSVs with
`pd.read_csv(..., header=None, float_precision="round_trip")`; the SDOF values are float32 in the
source and match it exactly after conversion to float32.

## Repository structure

```
src/
├── rt345_classify.py          Route 345 classification
├── sdof_classify.py           SDOF classification
├── bridge_3d.py              builds the 3D visualization page
├── bridge_3d_template.html     page template (three.js)
├── modal_page.py              builds the phase 5 results page
├── anomaly_page.py            data of its anomaly detection tab
├── modal_page_template.html   page template
├── encrypt_page.mjs           password protected copy for GitHub Pages (Node.js)
└── report_figures.py              Figures 1–3 and 6 of the interim report
docs/index.html              published page (encrypted)
ENG401_Ara_Rapor_Bilgisayar_Muhendisligi.docx   interim report
requirements.txt
```

## Libraries

Python 3.12, NumPy, pandas, h5py (HDF5), Matplotlib and three.js (r160, loaded from a CDN).
