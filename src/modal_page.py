"""
ENG401 - Phase 4: Rt345 modal results page (3D mode shapes of all states, MAC tables, data upload)

Usage :  python src/modal_page.py
Output:  4.Aşama/modal_page.html  (opens in a browser, single page, Turkish / English interface)
         The phase 3 page (3.Aşama/modal_page.html) is final and is not written by this script.
         tab "3B Köprü"     : mode shapes of Baseline 1-2 and Damage 1-6 at the sensor positions (three.js); views
                              "Saydam model", "Yapısal bileşenler", "Teknik çizim": transparent model, exploded view
                              and drawing of the north span with the damage locations; dimensions from the data set paper (Whelan, Gangone & Janoyan 2025,
                              J. Bridge Eng. 30(7), 04725001, Figs. 2, 3, 5), constants in the template
         tab "MAC tabloları": MAC tables with the mean and standard deviation of the test frequencies of each
                              mode, MAC graph, frequency scatter and a 3D MAC bar graph
         tab "Veri yükle"   : change the MAC tables by editing cells or uploading a CSV / xlsx file
         three.js (r160) and SheetJS (xlsx upload) are loaded from a CDN; the tables also work offline.

Data sources (provided by the Civil Engineering team, used as given):
- 3.Aşama/Mac Değerleri/Mac Değerleri/baseline_macdegerleri_<y|z>.xlsx
      one sheet per baseline (Base1_*, Base2_*): matched mode, frequency of each test (Hz), MAC between tests
- 3.Aşama/Mac Değerleri/Mac Değerleri/Hasarlı_Damage<k>_MAC/Damage<k>_Capraz_MAC_<Y|Z>.xlsx
      same columns for the damaged states (damage_6 has four tests)
- 2.Aşama/Hasarsız Modlar_son/Hasarsız Modlar_son/Baseline<b>/TEST <t>/*_<y|z>.xlsx      undamaged mode shapes
- 3.Aşama/Hasarlı Modes Reel sayı/Hasarlı Modes Reel sayı/Damage<k> Test<t>/*_<y|z>.xlsx  damaged mode shapes
      (row i = sensor A<i>, columns Mode 1..8; header rows are written differently or missing in some files)
- dataset/Rt345Bridge.h5.v2/Rt345Bridge.h5   sensor positions ('position' attribute of A01..A30)

The MAC columns are not in the same order in every file (MAC_1_2, MAC_1_3, MAC_2_3 or MAC_1_2, MAC_2_3,
MAC_1_3); they are read by name and shown in the order 1-2, 1-3, 1-4, 2-3, 2-4, 3-4. The mean, standard
deviation (n-1) and coefficient of variation of each mode's test frequencies are computed in the page from
the table values, so they follow any change made in the "Veri yükle" tab.

Required packages:  pip install h5py numpy
"""
import html
import json
import re
import zipfile
from pathlib import Path

from bridge_3d import MODE_FOLDER as UNDAMAGED_FOLDER, SENSORS, sensor_positions

PROJECT = Path(__file__).resolve().parents[1]
MAC_FOLDER = PROJECT / "3.Aşama" / "Mac Değerleri" / "Mac Değerleri"
DAMAGED_FOLDER = PROJECT / "3.Aşama" / "Hasarlı Modes Reel sayı" / "Hasarlı Modes Reel sayı"
OUTPUT = PROJECT / "4.Aşama" / "modal_page.html"
TEMPLATE = Path(__file__).with_name("modal_page_template.html")


def read_sheets(path):
    """{sheet name: rows} of an xlsx file; cells are str or float, empty cells None.
    The XML inside the xlsx is read directly so that openpyxl is not required."""
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        shared = []
        if "xl/sharedStrings.xml" in names:
            xml = z.read("xl/sharedStrings.xml").decode()
            shared = [html.unescape("".join(re.findall(r"<t[^>]*>([^<]*)</t>", si)))
                      for si in re.findall(r"<si>(.*?)</si>", xml, re.S)]
        titles = [html.unescape(t) for t in re.findall(r'<sheet [^>]*name="([^"]+)"', z.read("xl/workbook.xml").decode())]
        files = sorted((n for n in names if re.fullmatch(r"xl/worksheets/sheet\d+\.xml", n)),
                       key=lambda n: int(re.search(r"(\d+)\.xml", n).group(1)))
        sheets = {}
        for title, name in zip(titles, files):
            rows = []
            for r in re.findall(r"<row[^>]*>(.*?)</row>", z.read(name).decode(), re.S):
                cells = {}
                for ref, attr, body in re.findall(r'<c r="([A-Z]+)\d+"([^>]*?)(?:/>|>(.*?)</c>)', r, re.S):
                    v = re.search(r"<v>(.*?)</v>", body)
                    if 't="s"' in attr:
                        val = shared[int(v.group(1))]
                    elif 't="inlineStr"' in attr:
                        val = html.unescape("".join(re.findall(r"<t[^>]*>([^<]*)</t>", body)))
                    elif v:
                        val = html.unescape(v.group(1)) if 't="str"' in attr else float(v.group(1))
                    else:
                        continue
                    col = 0
                    for ch in ref:
                        col = col * 26 + ord(ch) - 64
                    cells[col - 1] = val
                if cells:
                    rows.append([cells.get(i) for i in range(max(cells) + 1)])
            sheets[title] = rows
    return sheets


def number(v, where):
    """Cell value as float; a number typed as text in Excel ("26.88") is accepted and reported."""
    if isinstance(v, float):
        return v, None
    try:
        return float(str(v).strip().replace(",", ".")), {
            "tr": f"{where}: '{v}' değeri xlsx dosyasında metin olarak kaydedilmiş; sayı olarak gösterilmektedir.",
            "en": f"{where}: the value '{v}' is stored as text in the xlsx file; it is shown as a number."}
    except ValueError:
        raise ValueError(f"{where}: '{v}' is not a number") from None


def parse_table(rows, where):
    """Table with a header row 'Mod/Eslestirilen_Mod, Test_1.., MAC_i_j..' followed by 'Mod k' rows."""
    h = next(i for i, r in enumerate(rows) if r and r[0] in ("Mod", "Eslestirilen_Mod"))
    header = [str(c).strip() for c in rows[h]]
    tests = [c for c in header if re.fullmatch(r"Test_\d", c)]
    macs = sorted((c for c in header if re.fullmatch(r"MAC_\d_\d", c)), key=lambda c: (c[4], c[6]))
    body = [r for r in rows[h + 1:] if r and isinstance(r[0], str) and r[0].startswith("Mod")]
    assert len(body) == 8, f"{where}: expected 8 mode rows, got {len(body)}"
    notes, freq, mac = [], [], []
    for r in body:
        cell = dict(zip(header, r))
        fr, mc = [], []
        for c in tests:
            x, note = number(cell[c], f"{where}, {r[0]}, {c}")
            fr.append(x)
            notes += [note] if note else []
        for c in macs:
            x, note = number(cell[c], f"{where}, {r[0]}, {c}")
            assert 0 <= x <= 1, f"{where}, {r[0]}, {c}: MAC {x} outside 0..1"
            mc.append(x)
            notes += [note] if note else []
        freq.append(fr)
        mac.append(mc)
    sources = []
    for r in rows[:h]:  # baseline sheets list the frequency files used
        if r and r[0] == "Kaynak Dosyalar:":
            sources = [c for c in r[1:] if c]
    return {"modes": [re.sub(r"\s+", " ", r[0]).strip() for r in body],
            "tests": [t.replace("_", " ") for t in tests],
            "pairs": [f"{c[4]}–{c[6]}" for c in macs],
            "freq": freq, "mac": mac, "sources": sources}, notes


def build_data():
    states, notes = [], []
    for b in (1, 2):
        states.append({"name": f"Baseline {b}", "kind": "undamaged", "dirs": {}})
    for d in "yz":
        path = MAC_FOLDER / f"baseline_macdegerleri_{d}.xlsx"
        for title, rows in read_sheets(path).items():
            b = int(re.match(r"Base(\d)", title).group(1))
            t, n = parse_table(rows, f"{path.name} / {title}")
            t["file"] = f"{path.name} / {title}"
            states[b - 1]["dirs"][d] = t
            notes += n
    for k in range(1, 7):
        state = {"name": f"Damage {k}", "kind": "damaged", "dirs": {}}
        for d in "yz":
            path = MAC_FOLDER / f"Hasarlı_Damage{k}_MAC" / f"Damage{k}_Capraz_MAC_{d.upper()}.xlsx"
            (title, rows), = read_sheets(path).items()
            t, n = parse_table(rows, path.name)
            t["file"] = f"{path.parent.name}/{path.name}"
            state["dirs"][d] = t
            notes += n
        states.append(state)
    for s in states:
        assert set(s["dirs"]) == {"y", "z"}, f"{s['name']}: missing direction"
    return {"states": states, "notes": notes}


def read_modes(path):
    """30 x 8 mode shape matrix of one xlsx file: numeric rows only (header rows, if any, are skipped)."""
    (_, rows), *_ = read_sheets(path).items()
    X = [r[:8] for r in rows if len(r) >= 8 and all(isinstance(v, float) for v in r[:8])]
    assert len(X) == 30, f"{path}: expected 30 sensor rows, got {len(X)}"
    return X


def mode_shapes():
    """Mode shapes of every state and test, in the order of the MAC states (Baseline 1-2, Damage 1-6)."""
    folders = [[UNDAMAGED_FOLDER / f"Baseline{b}" / f"TEST {t}" for t in (1, 2, 3)] for b in (1, 2)]
    for k in range(1, 7):
        folders.append(sorted(DAMAGED_FOLDER.glob(f"Damage{k} Test*"), key=lambda p: int(p.name[-1])))
    states = []
    for tests in folders:
        state = []
        for folder in tests:
            test = {"name": "Test " + folder.name[-1]}
            for d in "yz":
                f, = folder.glob(f"*_{d}.xlsx")
                test[d] = [list(c) for c in zip(*read_modes(f))]  # [mode][sensor], values as given
                test["file_" + d] = f.relative_to(PROJECT).as_posix()
            state.append(test)
        states.append(state)
    return {"sensors": SENSORS, "positions": sensor_positions(), "states": states}


if __name__ == "__main__":
    data = build_data()
    data["bridge"] = mode_shapes()
    for s, b in zip(data["states"], data["bridge"]["states"]):
        assert len(b) == len(s["dirs"]["z"]["tests"]), f"{s['name']}: mode shape tests do not match the MAC table"
    page = TEMPLATE.read_text(encoding="utf-8").replace("/*__DATA__*/null", json.dumps(data, ensure_ascii=False))
    OUTPUT.write_text(page, encoding="utf-8")
    for n in data["notes"]:
        print("note:", n["en"])
    print(f"{OUTPUT.relative_to(PROJECT)} written")
