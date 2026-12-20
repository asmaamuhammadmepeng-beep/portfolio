"""PDF and Excel reports, each with the psychrometric chart embedded."""
from __future__ import annotations

import datetime as _dt
import html
import io

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from . import __version__
from .chart import draw_chart
from .engine import Result, tons
from .units import FIELDS, Fmt, checks, decimals, label, n, selection_rows, site, to_disp

INPUT_LABELS = [
    ("loc", "Design city"), ("elev", "Elevation"), ("oaDB", "Outdoor dry-bulb"), ("oaWB", "Outdoor wet-bulb"),
    ("rmDB", "Room dry-bulb"), ("rmRH", "Room RH"), ("qs", "Room sensible load"), ("ql", "Room latent load"),
    ("flowMode", "Airflow method"), ("supV", "Supply airflow"), ("supDT", "Room − supply ΔT"),
    ("oaV", "Outdoor airflow"), ("retDT", "Return duct gain"), ("fanDT", "Fan + duct heat"),
    ("fanPos", "Fan arrangement"), ("coilType", "Coil type"), ("ewt", "Chilled water entering"),
    ("lwt", "Chilled water leaving"), ("refrigerant", "Refrigerant"), ("sst", "Saturated suction temp."),
    ("tcond", "Condensing temp."), ("adpMin", "Lowest practical ADP"), ("fv", "Design face velocity"),
    ("maxRH", "Max off-coil RH"), ("reheat", "Reheat"),
]
RATING_LABELS = [
    ("elev", "Elevation"), ("oaDB", "Outdoor (condenser) dry-bulb"), ("oaWB", "Outdoor (condenser) wet-bulb"),
    ("onDB", "Entering coil dry-bulb"), ("onWB", "Entering coil wet-bulb"), ("supV", "Airflow"),
    ("ratedQt", "Rated total capacity"), ("ratedQs", "Rated sensible capacity"), ("ratedFan", "Fan heat"),
    ("powerIn", "Unit power input"), ("face", "Coil face area"), ("coilType", "Coil type"),
    ("refrigerant", "Refrigerant"), ("sst", "Saturated suction temp."), ("ewt", "Chilled water entering"),
    ("lwt", "Chilled water leaving"),
]
CHOICES = {"flowMode": {"given": "Given airflow", "dt": "From supply ΔT"},
           "fanPos": {"draw": "Draw-through", "blow": "Blow-through"},
           "coilType": {"chw": "Chilled water", "dx": "DX (direct expansion)"},
           "reheat": {"auto": "Automatic", "off": "Never"}}
LEVEL = {"ok": "OK", "warn": "Caution", "bad": "Fail", "info": "Note"}


def input_rows(r: Result, sys: str):
    i = r.inputs
    dx = i["coilType"] == "dx"
    rows = []
    labels = RATING_LABELS if r.mode == "rating" else INPUT_LABELS
    for k, lab in labels:
        if dx and k in ("ewt", "lwt"):
            continue
        if not dx and k in ("refrigerant", "sst", "tcond"):
            continue
        if r.mode == "design" and (k == "supV" and i["flowMode"] != "given" or k == "supDT" and i["flowMode"] != "dt"):
            continue
        if k in FIELDS:
            kind = FIELDS[k]
            rows.append((lab, f"{n(to_disp(kind, sys, i[k]), decimals(kind, sys))} {label(kind, sys)}"))
        else:
            rows.append((lab, CHOICES.get(k, {}).get(i[k], str(i[k]))))
    return rows


def state_rows(r: Result, f: Fmt):
    head = ["No.", "Point", "Dry-bulb", "Wet-bulb", "RH", "Humidity ratio", "Enthalpy", "Spec. volume", "Dew point"]
    body = [[s.no, s.name, f.T(s.t), f.T(s.wb), f"{s.rh * 100:.0f}%", f.W(s.w), f.h(s.t, s.w), f.v(s.v), f.T(s.dp)]
            for s in r.states]
    return head, body


def chart_png(r: Result, sys: str, width_in=10.0, height_in=6.2, dpi=170) -> bytes:
    fig = Figure(figsize=(width_in, height_in), dpi=dpi)
    FigureCanvasAgg(fig)
    draw_chart(fig, r, sys, theme="print")
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=dpi, facecolor="white")
    return buf.getvalue()


def headline(r: Result, f: Fmt):
    big, unit = f.Qbig(r.qt)
    if r.mode == "rating":
        return [("Rated total (gross)", f"{big} {unit}", f"{n(tons(r.qt), 2)} TR"),
                ("Net capacity", f"{f.Qbig(r.net)[0]} {unit}", f"{n(tons(r.net), 2)} TR after fan heat"),
                ("ADP / bypass factor", f"{f.T(r.adp)} / {n(r.bf, 2)}", f"coil SHR {n(r.cshr, 2)}"),
                ("Leaving coil", f.T(r.t_off) + " DB", f"{f.flow(r.vs)}")]
    return [("Total coil capacity", f"{big} {unit}", f"{n(tons(r.qt), 1)} TR"),
            ("Sensible / latent", f"{f.Qbig(r.qs)[0]} / {f.Qbig(r.ql)[0]} {unit}", f"coil SHR {n(r.cshr, 2)}"),
            ("ADP / bypass factor", f"{f.T(r.adp)} / {n(r.bf, 2)}", f"room SHR {n(r.rshr, 2)}"),
            ("Supply airflow", f.flow(r.vs), f"off-coil {f.T(r.t_off)}")]


# ---------------------------------------------------------------- PDF
def export_pdf(path: str, r: Result, sys: str, project: str = "") -> None:
    from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QMarginsF, QSizeF, QUrl
    from PySide6.QtGui import QImage, QPageLayout, QPageSize, QPdfWriter, QTextDocument

    from .logo import logo_pixmap

    f = Fmt(sys)
    e = html.escape
    doc = QTextDocument()
    img = QImage.fromData(chart_png(r, sys))
    doc.addResource(QTextDocument.ImageResource, QUrl("mem:chart.png"), img)
    logo = logo_pixmap(160).toImage()
    doc.addResource(QTextDocument.ImageResource, QUrl("mem:logo.png"), logo)

    cards = "".join(f"<td style='background:#f1efff;padding:8px 10px'><span style='color:#555b7a;font-size:8pt'>"
                    f"{e(a)}</span><br><b style='font-size:14pt'>{e(b)}</b><br>"
                    f"<span style='color:#555b7a;font-size:8pt'>{e(c)}</span></td>" for a, b, c in headline(r, f))
    head, body = state_rows(r, f)
    st = ("<tr>" + "".join(f"<th align='left' style='background:#2a1f7a;color:white;padding:4px'>{e(h)}</th>"
                           for h in head) + "</tr>" +
          "".join("<tr>" + "".join(f"<td style='padding:4px;border-bottom:1px solid #ddd'>{e(str(c))}</td>"
                                   for c in row) + "</tr>" for row in body))

    def kv(rows):
        return "".join(f"<tr><td style='padding:3px 6px;color:#444'>{e(a)}</td>"
                       f"<td align='right' style='padding:3px 6px'><b>{e(b)}</b></td></tr>" for a, b in rows)
    colors = {"ok": "#0b7a3b", "warn": "#a36200", "bad": "#d7263d", "info": "#555b7a"}
    ck = "".join(f"<tr><td style='padding:4px;color:{colors[l]}'><b>{LEVEL[l]}</b></td>"
                 f"<td style='padding:4px'>{e(t)}</td></tr>" for l, t in checks(r, f))
    parts = "".join(f"<tr><td style='padding:3px 6px'>{e(a)}</td><td align='right' style='padding:3px 6px'>"
                    f"{e(f.Q(v))}</td></tr>" for a, v in r.parts)
    today = _dt.date.today().strftime("%d %b %Y")
    title = e(project) if project else ("Unit rating check" if r.mode == "rating" else "Cooling coil sizing report")
    doc.setHtml(f"""
    <html><body style="font-family:'Segoe UI',Arial,sans-serif;font-size:9pt;color:#101225">
    <table width="100%"><tr><td width="70"><img src="mem:logo.png" width="60" height="60"></td>
      <td><span style="font-size:20pt;font-weight:bold">{title}</span><br>
      <span style="color:#555b7a">AH Coil {__version__} · {e(site(r))} · {sys} units · {today}</span></td></tr></table>
    <br><table width="100%" cellspacing="4"><tr>{cards}</tr></table>
    <h3>Psychrometric chart</h3>
    <img src="mem:chart.png" width="690">
    <h3>State points</h3>
    <table width="100%" cellspacing="0">{st}</table>
    <h3>Design inputs</h3><table width="100%" cellspacing="0">{kv(input_rows(r, sys))}</table>
    <h3>Coil selection data</h3><table width="100%" cellspacing="0">{kv(selection_rows(r, f))}</table>
    <h3>{'Capacity breakdown' if r.mode == 'rating' else 'Coil load breakdown'}</h3><table width="60%" cellspacing="0">{parts}</table>
    <h3>Design checks</h3><table width="100%" cellspacing="0">{ck}</table>
    <p style="color:#555b7a;font-size:8pt">Properties from ASHRAE Fundamentals equations, corrected for site elevation.
    City design conditions are approximate 0.4% values; confirm with ASHRAE climatic data or local code.
    DX compressor figures are estimates; confirm with manufacturer selection software.</p>
    </body></html>""")
    w = QPdfWriter(path)
    w.setPageSize(QPageSize(QPageSize.A4))
    w.setPageMargins(QMarginsF(14, 14, 14, 14), QPageLayout.Millimeter)
    w.setResolution(110)
    w.setTitle("AH Coil report")
    w.setCreator(f"AH Coil {__version__}")
    doc.setPageSize(QSizeF(w.width(), w.height()))
    doc.print_(w)


# ---------------------------------------------------------------- Excel
def export_excel(path: str, r: Result, sys: str, project: str = "") -> None:
    from openpyxl import Workbook
    from openpyxl.chart import BarChart, Reference
    from openpyxl.drawing.image import Image as XLImage
    from openpyxl.styles import Alignment, Font, PatternFill

    f = Fmt(sys)
    wb = Workbook()
    violet = PatternFill("solid", fgColor="2A1F7A")
    pale = PatternFill("solid", fgColor="F1EFFF")
    hfont = Font(bold=True, color="FFFFFF")
    level_fill = {"ok": "D8F3E3", "warn": "FFF1D6", "bad": "FDDDE0", "info": "ECEDF3"}

    def header(ws, row, cols):
        for c, v in enumerate(cols, 1):
            cell = ws.cell(row=row, column=c, value=v)
            cell.fill, cell.font = violet, hfont

    # Summary
    ws = wb.active
    ws.title = "Summary"
    ws["A1"] = project or ("Unit rating check" if r.mode == "rating" else "Cooling coil sizing report")
    ws["A1"].font = Font(bold=True, size=18)
    ws["A2"] = f"AH Coil {__version__} · {site(r)} · {sys} units · {_dt.date.today():%d %b %Y}"
    ws["A2"].font = Font(color="555B7A")
    row = 4
    for a, b, c in headline(r, f):
        ws.cell(row=row, column=1, value=a).fill = pale
        ws.cell(row=row, column=2, value=b).font = Font(bold=True, size=13)
        ws.cell(row=row, column=3, value=c).font = Font(color="555B7A")
        row += 1
    row += 1
    header(ws, row, ["Design input", "Value"])
    for a, b in input_rows(r, sys):
        row += 1
        ws.cell(row=row, column=1, value=a)
        ws.cell(row=row, column=2, value=b)
    row += 2
    header(ws, row, ["Coil selection", "Value"])
    for a, b in selection_rows(r, f):
        row += 1
        ws.cell(row=row, column=1, value=a)
        ws.cell(row=row, column=2, value=b).font = Font(bold=True)
    ws.column_dimensions["A"].width = 32
    ws.column_dimensions["B"].width = 40
    ws.column_dimensions["C"].width = 18
    png = chart_png(r, sys, 9.0, 5.6, 110)
    im = XLImage(io.BytesIO(png))
    im.width, im.height = 900, 560
    ws.add_image(im, "E4")

    # Psychrometric chart sheet (large)
    wc = wb.create_sheet("Psychrometric chart")
    wc["A1"] = "Psychrometric chart with process lines"
    wc["A1"].font = Font(bold=True, size=14)
    im2 = XLImage(io.BytesIO(chart_png(r, sys, 12, 7.4, 120)))
    im2.width, im2.height = 1200, 740
    wc.add_image(im2, "A3")

    # State points (numeric columns for further calculation)
    sp = wb.create_sheet("State points")
    tu, wu = label("T", sys), ("g/kg" if sys == "SI" else "gr/lb")
    hu, vu = ("kJ/kg" if sys == "SI" else "Btu/lb"), ("m³/kg" if sys == "SI" else "ft³/lb")
    header(sp, 1, ["No.", "Point", f"Dry-bulb {tu}", f"Wet-bulb {tu}", "RH %", f"Humidity ratio {wu}",
                   f"Enthalpy {hu}", f"Spec. volume {vu}", f"Dew point {tu}"])
    from . import psychro as ps
    for k, s in enumerate(r.states, 2):
        vals = [s.no, s.name, to_disp("T", sys, s.t), to_disp("T", sys, s.wb), s.rh * 100,
                s.w * (1000 if sys == "SI" else 7000),
                s.h if sys == "SI" else ps.h_ip(s.t, s.w),
                s.v if sys == "SI" else s.v * 16.0185, to_disp("T", sys, s.dp)]
        for c, v in enumerate(vals, 1):
            cell = sp.cell(row=k, column=c, value=round(v, 3) if isinstance(v, float) else v)
            if isinstance(v, float):
                cell.number_format = "0.00"
    if r.adp is not None:
        k = len(r.states) + 3
        sp.cell(row=k, column=2, value="Apparatus dew point")
        sp.cell(row=k, column=3, value=round(to_disp("T", sys, r.adp), 2))
        sp.cell(row=k + 1, column=2, value="Bypass factor")
        sp.cell(row=k + 1, column=3, value=round(r.bf, 3))
    for col, wdt in zip("ABCDEFGHI", (6, 24, 14, 14, 9, 20, 16, 18, 14)):
        sp.column_dimensions[col].width = wdt

    # Load breakdown with a native bar chart
    lb = wb.create_sheet("Load breakdown")
    qu = "kW" if sys == "SI" else "MBH"
    header(lb, 1, ["Component", f"Load {qu}"])
    for k, (a, v) in enumerate(r.parts, 2):
        lb.cell(row=k, column=1, value=a)
        lb.cell(row=k, column=2, value=round(v if sys == "SI" else v * 3.41214, 2))
    last = len(r.parts) + 1
    lb.cell(row=last + 1, column=1, value="Coil total").font = Font(bold=True)
    lb.cell(row=last + 1, column=2, value=round(r.qt if sys == "SI" else r.qt * 3.41214, 2)).font = Font(bold=True)
    bc = BarChart()
    bc.type = "bar"
    bc.title = "Capacity breakdown" if r.mode == "rating" else "Where the coil load comes from"
    bc.y_axis.title = qu
    bc.legend = None
    bc.add_data(Reference(lb, min_col=2, min_row=1, max_row=last), titles_from_data=True)
    bc.set_categories(Reference(lb, min_col=1, min_row=2, max_row=last))
    bc.width, bc.height = 18, 9
    lb.add_chart(bc, "D2")
    lb.column_dimensions["A"].width = 24
    lb.column_dimensions["B"].width = 14

    # Checks
    ck = wb.create_sheet("Checks")
    header(ck, 1, ["Result", "Check"])
    for k, (l, t) in enumerate(checks(r, f), 2):
        a = ck.cell(row=k, column=1, value=LEVEL[l])
        a.fill = PatternFill("solid", fgColor=level_fill[l])
        b = ck.cell(row=k, column=2, value=t)
        b.alignment = Alignment(wrap_text=True, vertical="top")
    ck.column_dimensions["A"].width = 10
    ck.column_dimensions["B"].width = 110
    wb.save(path)
