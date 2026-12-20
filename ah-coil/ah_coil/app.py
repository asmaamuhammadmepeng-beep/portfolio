"""AH Coil desktop application (PySide6)."""
from __future__ import annotations

import json
import os
import sys

from PySide6.QtCore import QPointF, QRectF, QSettings, Qt, QTimer
from PySide6.QtGui import QBrush, QColor, QFont, QPainter, QPainterPath, QPen, QRadialGradient
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QButtonGroup, QCheckBox, QComboBox,
                               QDoubleSpinBox, QFileDialog, QFrame, QGridLayout, QHBoxLayout, QHeaderView,
                               QLabel, QLineEdit, QMainWindow, QMessageBox, QPushButton, QScrollArea,
                               QSizePolicy, QStackedWidget, QTableWidget, QTableWidgetItem, QToolButton,
                               QVBoxLayout, QWidget)

import matplotlib
matplotlib.use("QtAgg")
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg  # noqa: E402
from matplotlib.figure import Figure  # noqa: E402

from . import __version__, psychro as ps  # noqa: E402
from . import theme  # noqa: E402
from .chart import chart_limits, draw_chart  # noqa: E402
from .engine import CITIES, DEFAULTS, EXAMPLES, REFRIGERANTS, calculate, tons  # noqa: E402
from .logo import logo_icon, logo_pixmap  # noqa: E402
from .reports import export_excel, export_pdf  # noqa: E402
from .units import FIELDS, Fmt, checks, decimals, label, n, report_text, selection_rows, to_disp, to_si  # noqa: E402

FONT_FAMILIES = ["Inter", "Segoe UI Variable Display", "Segoe UI", "SF Pro Display", "Helvetica Neue", "Arial"]


# ------------------------------------------------------------------ background and small graphics
class Background(QWidget):
    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = self.rect()
        p.fillRect(r, QColor("#090a26"))
        w, h = r.width(), r.height()
        for cx, cy, rad, col in ((0.12, 0.95, 0.55, QColor(124, 92, 255, 150)),
                                 (0.95, 0.45, 0.45, QColor(90, 120, 255, 120)),
                                 (0.80, 0.02, 0.35, QColor(200, 170, 255, 110)),
                                 (0.45, 0.55, 0.5, QColor(40, 30, 120, 90))):
            g = QRadialGradient(QPointF(cx * w, cy * h), rad * max(w, h))
            g.setColorAt(0, col)
            c2 = QColor(col)
            c2.setAlpha(0)
            g.setColorAt(1, c2)
            p.fillRect(r, QBrush(g))


class Mini(QWidget):
    """Small card graphics in the style of the dashboard reference."""

    def __init__(self, kind):
        super().__init__()
        self.kind = kind
        self.data = []
        self.setMinimumHeight(70)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    def set_data(self, data):
        self.data = data
        self.update()

    def paintEvent(self, _):
        if not self.data:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        white = QColor(255, 255, 255)
        if self.kind == "area":
            vals = self.data
            lo, hi = min(vals), max(vals)
            span = (hi - lo) or 1
            pts = [QPointF(8 + k * (w - 16) / (len(vals) - 1), h - 8 - (v - lo) / span * (h - 22))
                   for k, v in enumerate(vals)]
            path = QPainterPath(pts[0])
            for a, b in zip(pts, pts[1:]):
                mx = (a.x() + b.x()) / 2
                path.cubicTo(QPointF(mx, a.y()), QPointF(mx, b.y()), b)
            fill = QPainterPath(path)
            fill.lineTo(pts[-1].x(), h)
            fill.lineTo(pts[0].x(), h)
            fill.closeSubpath()
            g = QRadialGradient(QPointF(w * 0.7, h * 0.2), w)
            g.setColorAt(0, QColor(255, 255, 255, 70))
            g.setColorAt(1, QColor(255, 255, 255, 0))
            p.fillPath(fill, QBrush(g))
            p.setPen(QPen(white, 2.2))
            p.drawPath(path)
        elif self.kind == "bars":
            vals = [abs(v) for v in self.data]
            mx = max(vals) or 1
            k = len(vals)
            bw = min(16, (w - 16) / (k * 1.8))
            gap = (w - 16 - bw * k) / max(k - 1, 1)
            big = vals.index(max(vals))
            for i, v in enumerate(vals):
                bh = max(v / mx * (h - 12), 3)
                c = QColor(255, 255, 255, 235 if i == big else 120)
                p.setBrush(c)
                p.setPen(Qt.NoPen)
                p.drawRoundedRect(QRectF(8 + i * (bw + gap), h - bh, bw, bh), 3, 3)
        elif self.kind == "pie":
            frac = max(min(self.data[0], 1), 0)
            d = min(w, h) - 6
            rect = QRectF(w - d - 8, h - d - 3, d, d)
            p.setPen(QPen(QColor(9, 10, 38, 200), 2))
            p.setBrush(QColor(255, 255, 255, 95))
            p.drawEllipse(rect)
            p.setBrush(QColor(255, 255, 255, 235))
            p.drawPie(rect, 90 * 16, int(-frac * 360 * 16))
            p.setPen(QColor(theme.MUTED))
            f = p.font()
            f.setPixelSize(12)
            p.setFont(f)
            p.drawText(QRectF(8, h - 40, w - d - 20, 18), Qt.AlignLeft, f"Sensible {frac * 100:.0f}%")
            p.drawText(QRectF(8, h - 22, w - d - 20, 18), Qt.AlignLeft, f"Latent {(1 - frac) * 100:.0f}%")
        elif self.kind == "ring":
            frac = max(min(self.data[0], 1), 0)
            d = min(w, h) - 10
            rect = QRectF(w - d - 10, h - d - 5, d, d)
            p.setPen(QPen(QColor(255, 255, 255, 50), 9, Qt.SolidLine, Qt.FlatCap))
            p.drawArc(rect, 0, 360 * 16)
            p.setPen(QPen(white, 9, Qt.SolidLine, Qt.RoundCap))
            p.drawArc(rect, 90 * 16, int(-frac * 360 * 16))
            p.setPen(QColor(theme.MUTED))
            f = p.font()
            f.setPixelSize(12)
            p.setFont(f)
            p.drawText(QRectF(8, h - 40, w - d - 24, 36), Qt.AlignLeft | Qt.AlignBottom | Qt.TextWordWrap,
                       f"Contact factor\n{frac:.2f}")


class HBars(QWidget):
    def __init__(self):
        super().__init__()
        self.rows = []
        self.unit = "kW"

    def set_rows(self, rows, fmt):
        self.rows, self.fmt = rows, fmt
        self.setMinimumHeight(30 * len(rows) + 6)
        self.update()

    def paintEvent(self, _):
        if not self.rows:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w = self.width()
        mx = max(abs(v) for _, v in self.rows) or 1
        colors = {"Outdoor air": "#ff5c7a", "Room sensible": "#7fd3ff", "Room latent": "#7fd3ff",
                  "Reheat": "#ff9f43"}
        f = p.font()
        f.setPixelSize(13)
        p.setFont(f)
        lw, vw = 140, 96
        for i, (lab, v) in enumerate(self.rows):
            y = i * 30 + 4
            p.setPen(QColor(theme.INK))
            p.drawText(QRectF(0, y, lw, 22), Qt.AlignVCenter | Qt.AlignLeft, lab)
            bw = max(abs(v) / mx * (w - lw - vw - 12), 2)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(colors.get(lab, theme.VIOLET)))
            p.drawRoundedRect(QRectF(lw, y + 3, bw, 16), 4, 4)
            p.setPen(QColor(theme.MUTED))
            q = self.fmt.Qbig(v)
            p.drawText(QRectF(w - vw, y, vw, 22), Qt.AlignVCenter | Qt.AlignRight, f"{q[0]} {q[1]}")


def card():
    f = QFrame()
    f.setObjectName("card")
    return f


def lbl(text, name=None, wrap=False):
    w = QLabel(text)
    if name:
        w.setObjectName(name)
    if wrap:
        w.setWordWrap(True)
    return w


class StatCard(QFrame):
    def __init__(self, title, icon, kind):
        super().__init__()
        self.setObjectName("card")
        self.setMinimumHeight(170)
        v = QVBoxLayout(self)
        v.setContentsMargins(18, 16, 18, 14)
        v.setSpacing(2)
        top = QHBoxLayout()
        self.title = lbl(title, "cardTitle")
        top.addWidget(self.title)
        top.addStretch()
        ic = QLabel()
        ic.setPixmap(icon.pixmap(22, 22))
        top.addWidget(ic)
        v.addLayout(top)
        self.value = lbl("—", "cardValue")
        self.sub = lbl("", "cardSub")
        v.addWidget(self.value)
        v.addWidget(self.sub)
        self.mini = Mini(kind)
        v.addWidget(self.mini, 1)


# ------------------------------------------------------------------ chart widget
class ChartView(QWidget):
    def __init__(self):
        super().__init__()
        self.fig = Figure(figsize=(8, 5), dpi=100)
        self.canvas = FigureCanvasQTAgg(self.fig)
        self.canvas.setStyleSheet("background: transparent;")
        self.canvas.mpl_connect("resize_event", lambda e: self.r and self.set_result(self.r, self.sys, *self.layers))
        self.layers = (True, True)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(self.canvas)
        self.readout = QLabel(self)
        self.readout.setObjectName("readout")
        self.readout.hide()
        self.r = None
        self.sys = "SI"
        self.ax = None
        self.cross = None
        self.canvas.mpl_connect("motion_notify_event", self._move)
        self.canvas.mpl_connect("axes_leave_event", lambda e: self._leave())

    def set_result(self, r, sys, show_h=True, show_v=True):
        self.r, self.sys, self.layers = r, sys, (show_h, show_v)
        self.ax = draw_chart(self.fig, r, sys, "dark", show_h, show_v)
        self.cross = (self.ax.axvline(0, color=(1, 1, 1, 0.5), lw=0.8, ls=":", visible=False),
                      self.ax.axhline(0, color=(1, 1, 1, 0.5), lw=0.8, ls=":", visible=False))
        self.canvas.draw_idle()

    def _leave(self):
        self.readout.hide()
        if self.cross:
            for c in self.cross:
                c.set_visible(False)
            self.canvas.draw_idle()

    def _move(self, e):
        if not self.r or e.inaxes is not self.ax or e.xdata is None:
            self._leave()
            return
        f = Fmt(self.sys)
        t = to_si("T", self.sys, e.xdata)
        w = e.ydata / (1000 if self.sys == "SI" else 7000)
        P = self.r.p
        if w < 0:
            return
        if w > ps.w_sat(t, P):
            txt = "Above saturation (fog region)"
        else:
            txt = (f"DB {f.T(t)}  ·  WB {f.T(ps.wb_of(t, w, P))}\nRH {ps.rh_of(t, w, P) * 100:.0f}%  ·  "
                   f"W {f.W(w)}\nh {f.h(t, w)}  ·  DP {f.T(ps.dp_of(w, P))}")
        self.readout.setText(txt)
        self.readout.adjustSize()
        self.readout.move(14, 10)
        self.readout.show()
        self.cross[0].set_xdata([e.xdata, e.xdata])
        self.cross[1].set_ydata([e.ydata, e.ydata])
        for c in self.cross:
            c.set_visible(True)
        self.canvas.draw_idle()


# ------------------------------------------------------------------ main window
SECTIONS = [
    ("Calculation", [("mode", "What do you want to do?")]),
    ("Location and outdoor design", [("loc", "Design city"), ("elev", "Elevation"),
                                     ("oaDB", "Outdoor dry-bulb"), ("oaWB", "Outdoor wet-bulb (MCWB)")]),
    ("Unit rating (manufacturer data)", [("onDB", "Entering coil dry-bulb"), ("onWB", "Entering coil wet-bulb"),
                                         ("ratedQt", "Rated total capacity (gross)"),
                                         ("ratedQs", "Rated sensible capacity (gross)"),
                                         ("ratedFan", "Supply fan heat (0 if rating is net)"),
                                         ("powerIn", "Unit power input (0 = estimate)"),
                                         ("face", "Coil face area (0 = from velocity)")]),
    ("Room", [("rmDB", "Room dry-bulb"), ("rmRH", "Room relative humidity"),
              ("qs", "Room sensible load"), ("ql", "Room latent load")]),
    ("Airflow", [("flowMode", "Supply airflow method"), ("supV", "Supply airflow"),
                 ("supDT", "Room − supply ΔT"), ("oaV", "Outdoor airflow")]),
    ("Air handler gains", [("retDT", "Return duct / plenum gain"), ("fanDT", "Supply fan + duct heat"),
                           ("fanPos", "Fan arrangement")]),
    ("Coil", [("coilType", "Coil type"), ("ewt", "Chilled water entering"), ("lwt", "Chilled water leaving"),
              ("refrigerant", "Refrigerant"), ("sst", "Saturated suction temp."), ("tcond", "Condensing temp."),
              ("adpMin", "Lowest practical ADP"), ("fv", "Design face velocity"), ("maxRH", "Max off-coil RH"),
              ("reheat", "Reheat")]),
]
COMBOS = {
    "mode": [("design", "Size a coil from room loads"), ("rating", "Check a unit's rating (catalogue data)")],
    "flowMode": [("given", "I know the airflow"), ("dt", "Size it from supply ΔT")],
    "fanPos": [("draw", "Draw-through (fan after coil)"), ("blow", "Blow-through (fan before coil)")],
    "coilType": [("chw", "Chilled water"), ("dx", "DX (direct expansion)")],
    "refrigerant": [(x, x) for x in REFRIGERANTS],
    "reheat": [("auto", "Add when the coil can't reach the ADP"), ("off", "Never")],
}


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("AH Coil")
        self.setWindowIcon(logo_icon())
        self.resize(1400, 900)
        self.setMinimumSize(1100, 720)
        self.settings = QSettings("AH Coil", "AH Coil")
        self.unit = "SI"
        self.si = dict(DEFAULTS)
        self.show_h = self.show_v = True
        self._load()
        self.widgets = {}
        self.rows = {}
        self.unit_groups = []
        self.city_combos = []
        self.r = None
        self.timer = QTimer(self, singleShot=True, interval=60, timeout=self.recalc)

        root = Background()
        self.setCentralWidget(root)
        outer = QHBoxLayout(root)
        outer.setContentsMargins(26, 26, 26, 26)
        outer.setSpacing(22)
        outer.addWidget(self._sidebar())
        panel = QFrame()
        panel.setObjectName("panel")
        pl = QVBoxLayout(panel)
        pl.setContentsMargins(34, 30, 34, 28)
        self.stack = QStackedWidget()
        pl.addWidget(self.stack)
        outer.addWidget(panel, 1)
        for page in (self._dashboard(), self._inputs(), self._report(), self._settings_page(), self._about()):
            self.stack.addWidget(page)
        self._write_inputs()
        self._apply_visibility()
        self.recalc()

    # ---------------- persistence
    def _load(self):
        try:
            raw = self.settings.value("state")
            if raw:
                d = json.loads(raw)
                self.si.update({k: v for k, v in d.get("si", {}).items() if k in DEFAULTS})
                self.unit = d.get("unit", "SI")
                self.show_h = d.get("show_h", True)
                self.show_v = d.get("show_v", True)
        except Exception:
            pass

    def _save(self):
        self.settings.setValue("state", json.dumps({"si": self.si, "unit": self.unit,
                                                    "show_h": self.show_h, "show_v": self.show_v}))

    # ---------------- sidebar
    def _sidebar(self):
        bar = QFrame()
        bar.setObjectName("sidebar")
        bar.setFixedWidth(76)
        v = QVBoxLayout(bar)
        v.setContentsMargins(12, 18, 12, 18)
        v.setSpacing(10)
        logo = QLabel()
        logo.setPixmap(logo_pixmap(46, self.devicePixelRatioF()))
        logo.setAlignment(Qt.AlignCenter)
        logo.setToolTip("AH Coil")
        v.addWidget(logo)
        v.addSpacing(18)
        self.nav = QButtonGroup(self)
        items = [(theme.icon_dashboard(), "Dashboard"), (theme.icon_sliders(), "Design inputs"),
                 (theme.icon_report(), "Report and export"), (theme.icon_gear(), "Settings")]
        for k, (ic, tip) in enumerate(items):
            b = self._navbtn(ic, tip, k)
            v.addWidget(b, 0, Qt.AlignHCenter)
        v.addStretch()
        v.addWidget(self._navbtn(theme.icon_info(), "About AH Coil", 4), 0, Qt.AlignHCenter)
        self.nav.buttons()[0].setChecked(True)
        return bar

    def _navbtn(self, icon, tip, idx):
        b = QToolButton()
        b.setObjectName("nav")
        b.setIcon(icon)
        b.setIconSize(icon.availableSizes()[0] if icon.availableSizes() else b.iconSize())
        b.setFixedSize(46, 46)
        b.setCheckable(True)
        b.setToolTip(tip)
        b.setCursor(Qt.PointingHandCursor)
        self.nav.addButton(b, idx)
        b.clicked.connect(lambda: self.stack.setCurrentIndex(idx))
        return b

    # ---------------- shared controls
    def _unit_toggle(self):
        box = QFrame()
        box.setObjectName("segBox")
        h = QHBoxLayout(box)
        h.setContentsMargins(3, 3, 3, 3)
        h.setSpacing(2)
        g = QButtonGroup(box)
        for u in ("SI", "IP"):
            b = QPushButton(u)
            b.setObjectName("seg")
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.setChecked(u == self.unit)
            g.addButton(b)
            h.addWidget(b)
            b.clicked.connect(lambda _=False, u=u: self.set_unit(u))
        self.unit_groups.append(g)
        return box

    def _city_combo(self):
        cb = QComboBox()
        cb.setMinimumWidth(190)
        region = None
        for name, reg, *_ in CITIES:
            if reg != region:
                cb.addItem(f"— {reg} —")
                cb.model().item(cb.count() - 1).setEnabled(False)
                region = reg
            cb.addItem(name, name)
        cb.addItem("Custom site", "custom")
        cb.currentIndexChanged.connect(lambda _: self._city_changed(cb))
        self.city_combos.append(cb)
        return cb

    # ---------------- pages
    def _dashboard(self):
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(18)
        top = QHBoxLayout()
        tv = QVBoxLayout()
        tv.setSpacing(6)
        tv.addWidget(lbl("Cooling Coil Capacity", "h1"))
        self.subtitle = lbl("", "sub")
        tv.addWidget(self.subtitle)
        top.addLayout(tv)
        top.addStretch()
        top.addWidget(self._city_combo(), 0, Qt.AlignTop)
        top.addSpacing(10)
        top.addWidget(self._unit_toggle(), 0, Qt.AlignTop)
        v.addLayout(top)
        v.addSpacing(6)
        cards = QHBoxLayout()
        cards.setSpacing(18)
        self.c_total = StatCard("Total capacity", theme.icon_trend(), "area")
        self.c_total.mini.setToolTip("Coil capacity as outdoor airflow rises from zero to twice the design value")
        self.c_split = StatCard("Sensible / latent", theme.icon_pie(), "pie")
        self.c_load = StatCard("Coil load sources", theme.icon_bars(), "bars")
        self.c_adp = StatCard("ADP / bypass factor", theme.icon_drop(), "ring")
        for c in (self.c_total, self.c_split, self.c_load, self.c_adp):
            cards.addWidget(c, 1)
        v.addLayout(cards)
        chart = card()
        cl = QVBoxLayout(chart)
        cl.setContentsMargins(14, 12, 14, 10)
        head = QHBoxLayout()
        head.addWidget(lbl("Psychrometric process", "section"))
        head.addStretch()
        self.legend = lbl("", "muted")
        head.addWidget(self.legend)
        cl.addLayout(head)
        self.chart = ChartView()
        cl.addWidget(self.chart, 1)
        v.addWidget(chart, 1)
        return w

    def _field(self, fid):
        if fid == "loc":
            return self._city_combo()
        if fid in COMBOS:
            cb = QComboBox()
            for val, text in COMBOS[fid]:
                cb.addItem(text, val)
            cb.currentIndexChanged.connect(lambda _: self._combo_changed(fid, cb))
            return cb
        sb = QDoubleSpinBox()
        sb.setButtonSymbols(QDoubleSpinBox.NoButtons)
        sb.setRange(-1e7, 1e8)
        if fid in ("rmRH", "maxRH"):
            sb.setRange(1, 100)
        sb.setMinimumWidth(92)
        sb.setMaximumWidth(140)
        sb.setAlignment(Qt.AlignRight)
        sb.valueChanged.connect(lambda val: self._spin_changed(fid, val))
        return sb

    def _inputs(self):
        w = QWidget()
        h = QHBoxLayout(w)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(22)
        left = QVBoxLayout()
        head = QHBoxLayout()
        tv = QVBoxLayout()
        tv.addWidget(lbl("Design Inputs", "h1"))
        tv.addWidget(lbl("Changes recalculate instantly.", "sub"))
        head.addLayout(tv)
        head.addStretch()
        head.addWidget(self._unit_toggle(), 0, Qt.AlignTop)
        left.addLayout(head)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        inner = QWidget()
        grid = QGridLayout(inner)
        grid.setContentsMargins(0, 8, 8, 8)
        grid.setSpacing(16)
        self.section_cards = {}
        for k, (title, fields) in enumerate(SECTIONS):
            c = card()
            self.section_cards[title] = c
            g = QGridLayout(c)
            g.setContentsMargins(18, 14, 18, 16)
            g.setHorizontalSpacing(10)
            g.setVerticalSpacing(8)
            g.addWidget(lbl(title, "section"), 0, 0, 1, 3)
            for row, (fid, text) in enumerate(fields, 1):
                wl = lbl(text)
                wid = self._field(fid)
                self.widgets[fid] = wid
                un = lbl("", "unit")
                un.setMinimumWidth(44)
                g.addWidget(wl, row, 0)
                if fid in FIELDS:
                    g.addWidget(wid, row, 1)
                    g.addWidget(un, row, 2)
                else:
                    g.addWidget(wid, row, 1, 1, 2)
                self.rows[fid] = (wl, wid, un)
            g.setRowStretch(len(fields) + 2, 1)
            g.setColumnStretch(0, 1)
            if title == "Calculation":
                ex = QComboBox()
                ex.addItem("Load an example…", None)
                for name in EXAMPLES:
                    ex.addItem(name, name)
                ex.activated.connect(lambda _=0, cb=ex: self._example(cb))
                self.example_combo = ex
                g.addWidget(lbl("Examples"), len(fields) + 1, 0)
                g.addWidget(ex, len(fields) + 1, 1, 1, 2)
                g.addWidget(lbl("Rating check: enter the entering-air condition, airflow and the manufacturer's "
                                "gross capacities to see the coil process, leaving air, ADP, bypass factor and EER.",
                                "muted", True), len(fields) + 2, 0, 1, 3)
            if title.startswith("Location"):
                g.addWidget(lbl("City values are approximate 0.4% cooling design DB with mean coincident WB. "
                                "Confirm with ASHRAE climatic data or local code (e.g. SBC 601) before final "
                                "selection.", "muted", True), len(fields) + 1, 0, 1, 3)
            grid.addWidget(c, k, 0)
        grid.setRowStretch(len(SECTIONS), 1)
        scroll.setWidget(inner)
        left.addWidget(scroll, 1)
        h.addLayout(left, 3)
        right = card()
        rl = QVBoxLayout(right)
        rl.setContentsMargins(14, 14, 14, 12)
        self.in_head = lbl("", "section")
        rl.addWidget(self.in_head)
        self.in_sub = lbl("", "muted", True)
        rl.addWidget(self.in_sub)
        self.chart2 = ChartView()
        rl.addWidget(self.chart2, 1)
        self.in_checks = lbl("", None, True)
        self.in_checks.setTextFormat(Qt.RichText)
        rl.addWidget(self.in_checks)
        right.setMaximumWidth(470)
        right.setMinimumWidth(360)
        h.addWidget(right, 2)
        return w

    def _table(self):
        t = QTableWidget()
        t.verticalHeader().hide()
        t.setEditTriggers(QAbstractItemView.NoEditTriggers)
        t.setSelectionMode(QAbstractItemView.NoSelection)
        t.setFocusPolicy(Qt.NoFocus)
        t.setShowGrid(False)
        t.horizontalHeader().setHighlightSections(False)
        return t

    def _report(self):
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(14)
        head = QHBoxLayout()
        tv = QVBoxLayout()
        tv.addWidget(lbl("Report & Export", "h1"))
        tv.addWidget(lbl("PDF and Excel reports include the psychrometric chart.", "sub"))
        head.addLayout(tv)
        head.addStretch()
        head.addWidget(self._unit_toggle(), 0, Qt.AlignTop)
        v.addLayout(head)
        bar = QHBoxLayout()
        self.project = QLineEdit()
        self.project.setPlaceholderText("Project name for the report (optional)")
        self.project.setText(self.settings.value("project", "") or "")
        self.project.textChanged.connect(lambda t: self.settings.setValue("project", t))
        bar.addWidget(self.project, 1)
        for text, fn, prim in (("Export PDF", self.export_pdf, True), ("Export Excel", self.export_excel, True),
                               ("Save chart image", self.save_chart, False), ("Copy report", self.copy_report, False)):
            b = QPushButton(text)
            if prim:
                b.setObjectName("primary")
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(fn)
            bar.addWidget(b)
        v.addLayout(bar)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        inner = QWidget()
        g = QGridLayout(inner)
        g.setContentsMargins(0, 4, 8, 8)
        g.setSpacing(16)
        c1 = card()
        l1 = QVBoxLayout(c1)
        l1.setContentsMargins(16, 14, 16, 14)
        l1.addWidget(lbl("State points", "section"))
        self.t_states = self._table()
        l1.addWidget(self.t_states)
        g.addWidget(c1, 0, 0, 1, 2)
        c2 = card()
        l2 = QVBoxLayout(c2)
        l2.setContentsMargins(16, 14, 16, 14)
        l2.addWidget(lbl("Coil selection data", "section"))
        self.t_sel = self._table()
        l2.addWidget(self.t_sel)
        g.addWidget(c2, 1, 0, 2, 1)
        c3 = card()
        l3 = QVBoxLayout(c3)
        l3.setContentsMargins(16, 14, 16, 14)
        l3.addWidget(lbl("Where the coil load comes from", "section"))
        self.hbars = HBars()
        l3.addWidget(self.hbars)
        self.bars_note = lbl("", "muted", True)
        l3.addWidget(self.bars_note)
        g.addWidget(c3, 1, 1)
        c4 = card()
        l4 = QVBoxLayout(c4)
        l4.setContentsMargins(16, 14, 16, 14)
        l4.addWidget(lbl("Checks before you lock the size", "section"))
        self.checks_lbl = lbl("", None, True)
        self.checks_lbl.setTextFormat(Qt.RichText)
        l4.addWidget(self.checks_lbl)
        l4.addStretch()
        g.addWidget(c4, 2, 1)
        g.setColumnStretch(0, 1)
        g.setColumnStretch(1, 1)
        scroll.setWidget(inner)
        v.addWidget(scroll, 1)
        return w

    def _settings_page(self):
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(16)
        v.addWidget(lbl("Settings", "h1"))
        v.addWidget(lbl("Units, chart layers and defaults.", "sub"))
        c = card()
        g = QGridLayout(c)
        g.setContentsMargins(20, 18, 20, 18)
        g.setVerticalSpacing(14)
        g.addWidget(lbl("Units", "section"), 0, 0)
        g.addWidget(self._unit_toggle(), 0, 1, Qt.AlignLeft)
        g.addWidget(lbl("Chart layers", "section"), 1, 0)
        ch = QCheckBox("Enthalpy lines")
        ch.setChecked(self.show_h)
        cv = QCheckBox("Specific volume lines")
        cv.setChecked(self.show_v)
        ch.toggled.connect(lambda b: self._layer("h", b))
        cv.toggled.connect(lambda b: self._layer("v", b))
        lay = QHBoxLayout()
        lay.addWidget(ch)
        lay.addWidget(cv)
        lay.addStretch()
        g.addLayout(lay, 1, 1)
        g.addWidget(lbl("Inputs", "section"), 2, 0)
        b = QPushButton("Reset to example (Jeddah office)")
        b.clicked.connect(self.reset)
        b2 = QPushButton("Load LG AK-Q320LC00 rating at 46 °C")
        b2.clicked.connect(lambda: self._load_named(list(EXAMPLES)[1]))
        bl = QHBoxLayout()
        bl.addWidget(b)
        bl.addWidget(b2)
        bl.addStretch()
        g.addLayout(bl, 2, 1)
        g.addWidget(lbl("Your inputs, units and project name are saved on this computer and restored the next "
                        "time AH Coil opens.", "muted", True), 3, 0, 1, 2)
        g.setColumnStretch(1, 1)
        v.addWidget(c)
        v.addStretch()
        return w

    def _about(self):
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(14)
        h = QHBoxLayout()
        lg = QLabel()
        lg.setPixmap(logo_pixmap(150, self.devicePixelRatioF()))
        h.addWidget(lg)
        h.addSpacing(18)
        tv = QVBoxLayout()
        tv.addStretch()
        tv.addWidget(lbl("AH Coil", "h1"))
        tv.addWidget(lbl(f"Version {__version__} · cooling coil sizing on the psychrometric chart", "sub"))
        tv.addStretch()
        h.addLayout(tv)
        h.addStretch()
        v.addLayout(h)
        c = card()
        cl = QVBoxLayout(c)
        cl.setContentsMargins(20, 18, 20, 18)
        txt = lbl(
            "<b>Method.</b> Room, return, outdoor and mixed (on-coil) states are plotted; the supply point comes "
            "from the room sensible and latent loads and lies on the room SHR line. Off-coil = supply minus fan "
            "and duct heat. Coil load = ṁ·(h<sub>on</sub> − h<sub>off</sub>) less the condensate enthalpy. The "
            "coil line is extended to the saturation curve for the apparatus dew point (ADP), and the bypass "
            "factor is (t<sub>off</sub> − ADP)/(t<sub>on</sub> − ADP). Reheat is added automatically when the "
            "coil line cannot reach a practical ADP.<br><br>"
            "<b>Properties.</b> ASHRAE Handbook — Fundamentals equations (Hyland–Wexler saturation pressure), "
            "with barometric pressure corrected for site elevation.<br><br>"
            "<b>Chilled water:</b> L/s = kW / (4.186·ΔT); GPM = BTU/h / (500·ΔT). <b>DX:</b> the ADP is checked "
            "against the saturated suction temperature (about 3 K / 5 °F minimum approach); compressor power and "
            "condenser heat rejection are estimates at 45% of Carnot COP.<br><br>"
            "<b>Before final selection</b> confirm design weather with ASHRAE climatic data or local code, and "
            "coil performance with the manufacturer's selection software.", None, True)
        txt.setTextFormat(Qt.RichText)
        cl.addWidget(txt)
        v.addWidget(c)
        v.addStretch()
        return w

    # ---------------- input handling
    def _write_inputs(self):
        for fid, wid in self.widgets.items():
            if fid in FIELDS:
                kind = FIELDS[fid]
                wid.blockSignals(True)
                wid.setDecimals(decimals(kind, self.unit))
                wid.setValue(to_disp(kind, self.unit, self.si[fid]))
                wid.blockSignals(False)
                self.rows[fid][2].setText(label(kind, self.unit))
            elif fid != "loc":
                wid.blockSignals(True)
                wid.setCurrentIndex(max(wid.findData(self.si[fid]), 0))
                wid.blockSignals(False)
        self._sync_cities()

    def _sync_cities(self):
        for cb in self.city_combos:
            cb.blockSignals(True)
            cb.setCurrentIndex(max(cb.findData(self.si["loc"]), 0))
            cb.blockSignals(False)

    def _spin_changed(self, fid, val):
        self.si[fid] = to_si(FIELDS[fid], self.unit, val)
        if fid in ("face", "powerIn"):
            self._apply_visibility()
        if fid in ("elev", "oaDB", "oaWB") and self.si["loc"] != "custom":
            self.si["loc"] = "custom"
            self._sync_cities()
        self.timer.start()

    def _combo_changed(self, fid, cb):
        self.si[fid] = cb.currentData()
        self._apply_visibility()
        self.timer.start()

    def _city_changed(self, cb):
        name = cb.currentData()
        if not name:
            return
        self.si["loc"] = name
        for c in CITIES:
            if c[0] == name:
                self.si.update(elev=float(c[2]), oaDB=c[3], oaWB=c[4])
        self._write_inputs()
        self.timer.start()

    def _example(self, cb):
        name = cb.currentData()
        if not name:
            return
        self.si = {**DEFAULTS, **EXAMPLES[name]}
        if "LG" in name and not self.project.text().strip():
            self.project.setText("LG AK-Q320LC00 rating check at 46 °C")
        self._write_inputs()
        self._apply_visibility()
        self.recalc()
        cb.setCurrentIndex(0)

    def _apply_visibility(self):
        dx = self.si["coilType"] == "dx"
        rating = self.si["mode"] == "rating"
        for title, c in self.section_cards.items():
            c.setVisible(not (rating and title in ("Room", "Air handler gains"))
                         and not (not rating and title.startswith("Unit rating")))
        vis = {"supV": rating or self.si["flowMode"] == "given",
               "supDT": not rating and self.si["flowMode"] == "dt",
               "flowMode": not rating, "oaV": not rating, "reheat": not rating, "maxRH": not rating,
               "adpMin": not rating, "fv": not rating or self.si["face"] <= 0, "loc": not rating,
               "tcond": dx and not (rating and self.si["powerIn"] > 0),
               "ewt": not dx, "lwt": not dx, "refrigerant": dx, "sst": dx}
        self.rows["oaDB"][0].setText("Outdoor (condenser) dry-bulb" if rating else "Outdoor dry-bulb")
        self.rows["oaWB"][0].setText("Outdoor (condenser) wet-bulb" if rating else "Outdoor wet-bulb (MCWB)")
        self.rows["supV"][0].setText("Airflow through coil" if rating else "Supply airflow")
        for fid, on in vis.items():
            for x in self.rows[fid]:
                x.setVisible(on)

    def _layer(self, which, on):
        if which == "h":
            self.show_h = on
        else:
            self.show_v = on
        self.recalc()

    def set_unit(self, u):
        self.unit = u
        for g in self.unit_groups:
            for b in g.buttons():
                b.setChecked(b.text() == u)
        self._write_inputs()
        self.recalc()

    def _load_named(self, name):
        i = self.example_combo.findData(name)
        self.example_combo.setCurrentIndex(i)
        self._example(self.example_combo)

    def reset(self):
        self.si = dict(DEFAULTS)
        self._write_inputs()
        self._apply_visibility()
        self.recalc()

    # ---------------- results
    def recalc(self):
        try:
            r = calculate(self.si)
        except (ZeroDivisionError, ValueError, OverflowError) as e:
            self.subtitle.setText(f"Check the inputs: {e}")
            return
        self.r = r
        f = Fmt(self.unit)
        big, unit = f.Qbig(r.qt)
        coil = "DX coil" if r.dx else "Chilled-water coil"
        self.subtitle.setText(f"{n(tons(r.qt), 1)} TR  ·  {r.inputs['loc'] if r.inputs['loc'] != 'custom' else 'Custom site'}"
                              f"  ·  {coil}  ·  Δh {f.dh(r.dh)}")
        rating = r.mode == "rating"
        if rating:
            name = self.project.text().strip() or "Unit rating check"
            self.subtitle.setText(f"{name}  ·  {f.T(r.t_on)}/{f.T(r.inputs['onWB'])} entering  ·  "
                                  f"{f.T(r.inputs['oaDB'])} outdoor  ·  {coil}")
        self.c_total.title.setText("Rated capacity (gross)" if rating else "Total capacity")
        self.c_total.value.setText(f"{big} {unit}")
        self.c_total.sub.setText(f"{n(tons(r.qt), 2)} TR gross · {n(tons(r.net), 2)} TR net" if rating
                                 else f"{n(tons(r.qt), 1)} tons of refrigeration")
        self.c_total.mini.set_data([s.h for s in r.states] if rating else self._capacity_curve())
        self.c_total.mini.setToolTip("Enthalpy along the process points" if rating else
                                     "Coil capacity as outdoor airflow rises from zero to twice the design value")
        self.c_load.title.setText("Capacity split" if rating else "Coil load sources")
        self.c_split.value.setText(f"{f.Qbig(r.qs)[0]} / {f.Qbig(r.ql)[0]}")
        self.c_split.sub.setText(f"{unit}  ·  coil SHR {n(r.cshr, 2)}" + ("" if r.mode == "rating" else f" (room {n(r.rshr, 2)})"))
        self.c_split.mini.set_data([r.cshr])
        top = max(r.parts, key=lambda x: x[1])
        self.c_load.value.setText(f.Qbig(top[1])[0] + " " + unit)
        self.c_load.sub.setText(f"largest: {top[0].lower()}")
        self.c_load.mini.set_data([v for _, v in r.parts])
        if r.adp is not None:
            self.c_adp.value.setText(f"{f.T(r.adp)} / {n(r.bf, 2)}")
            sub = (f"suction {f.T(r.dx['sst'])}, approach {f.dT(r.dx['approach'])}" if r.dx
                   else f"off-coil {f.T(r.t_off)}")
            self.c_adp.sub.setText(sub)
            self.c_adp.mini.set_data([1 - r.bf])
        else:
            self.c_adp.value.setText("No ADP")
            self.c_adp.sub.setText("coil line misses saturation")
            self.c_adp.mini.set_data([0])
        self.legend.setText("  ".join(f"{s.no} {s.name}" for s in r.states))
        self.chart.set_result(r, self.unit, self.show_h, self.show_v)
        self.chart2.set_result(r, self.unit, self.show_h, self.show_v)
        self.in_head.setText(f"{big} {unit}  ·  {n(tons(r.qt), 1)} TR")
        self.in_sub.setText(f"Sensible {f.Q(r.qs)} · latent {f.Q(r.ql)} · ADP {f.T(r.adp)} · BF {n(r.bf, 2)}")
        ck = checks(r, f)
        col = {"ok": theme.OK, "warn": theme.WARN, "bad": theme.BAD, "info": theme.INFO}
        html_ck = "".join(f"<p style='margin:0 0 8px 0'><span style='color:{col[l]}'>●</span>&nbsp; {t}</p>"
                          for l, t in ck)
        self.checks_lbl.setText(html_ck)
        issues = [x for x in ck if x[0] in ("bad", "warn")]
        self.in_checks.setText("".join(f"<p style='margin:0 0 6px 0'><span style='color:{col[l]}'>●</span>&nbsp; {t}</p>"
                                       for l, t in issues) or
                               f"<span style='color:{theme.OK}'>●</span>&nbsp; All coil checks pass.")
        # tables
        head = ["No.", "Point", "Dry-bulb", "Wet-bulb", "RH", "Humidity ratio", "Enthalpy", "Spec. volume", "Dew point"]
        rows = [[str(s.no), s.name, f.T(s.t), f.T(s.wb), f"{s.rh * 100:.0f}%", f.W(s.w), f.h(s.t, s.w), f.v(s.v),
                 f.T(s.dp)] for s in r.states]
        self._fill(self.t_states, head, rows)
        self._fill(self.t_sel, ["Item", "Value"], [list(x) for x in selection_rows(r, f)])
        self.hbars.set_rows(r.parts, f)
        if r.mode == "rating":
            self.bars_note.setText(f"Net capacity {f.Q(r.net)} ({n(tons(r.net), 2)} TR) = gross {f.Q(r.qt)} less "
                                   f"fan heat {f.Q(r.fan_kw)}.")
        else:
            self.bars_note.setText(f"Sum {f.Q(sum(v for _, v in r.parts))}; the coil total ({f.Q(r.qt)}) is slightly "
                                   "lower because the condensate carries some enthalpy away.")
        self._save()

    def _capacity_curve(self):
        """Coil capacity as outdoor airflow goes from 0 to twice the design value (card sparkline)."""
        out = []
        base = dict(self.si)
        oa = max(base["oaV"], 0.05 * self.r.vs)
        for k in range(9):
            try:
                out.append(calculate({**base, "oaV": oa * k / 4}).qt)
            except Exception:
                out.append(out[-1] if out else 0)
        return out

    def _fill(self, t, head, rows):
        t.setColumnCount(len(head))
        t.setRowCount(len(rows))
        t.setHorizontalHeaderLabels(head)
        for i, row in enumerate(rows):
            for j, val in enumerate(row):
                it = QTableWidgetItem(val)
                it.setTextAlignment((Qt.AlignLeft if j <= 1 and len(head) > 2 or j == 0 else Qt.AlignRight)
                                    | Qt.AlignVCenter)
                t.setItem(i, j, it)
        hh = t.horizontalHeader()
        hh.setSectionResizeMode(QHeaderView.ResizeToContents)
        hh.setStretchLastSection(False)
        hh.setSectionResizeMode(1 if len(head) > 2 else 0, QHeaderView.Stretch)
        t.resizeRowsToContents()
        t.setMinimumHeight(t.horizontalHeader().height() + sum(t.rowHeight(i) for i in range(len(rows))) + 6)

    # ---------------- export
    def _ask(self, title, name, filt):
        base = self.project.text().strip() or f"AH Coil - {self.si['loc']}"
        safe = "".join(ch for ch in base if ch not in '\\/:*?"<>|')
        path, _ = QFileDialog.getSaveFileName(self, title, os.path.join(os.path.expanduser("~"), safe + name), filt)
        return path

    def _done(self, path):
        QMessageBox.information(self, "AH Coil", f"Saved:\n{path}")

    def export_pdf(self):
        path = self._ask("Export PDF report", ".pdf", "PDF (*.pdf)")
        if path:
            try:
                export_pdf(path, self.r, self.unit, self.project.text().strip())
                self._done(path)
            except Exception as e:
                QMessageBox.warning(self, "AH Coil", f"Could not save the PDF:\n{e}")

    def export_excel(self):
        path = self._ask("Export Excel report", ".xlsx", "Excel workbook (*.xlsx)")
        if path:
            try:
                export_excel(path, self.r, self.unit, self.project.text().strip())
                self._done(path)
            except Exception as e:
                QMessageBox.warning(self, "AH Coil", f"Could not save the workbook:\n{e}")

    def save_chart(self):
        path = self._ask("Save chart image", " chart.png", "PNG image (*.png);;SVG image (*.svg)")
        if path:
            fig = Figure(figsize=(12, 7.4), dpi=150)
            from matplotlib.backends.backend_agg import FigureCanvasAgg
            FigureCanvasAgg(fig)
            draw_chart(fig, self.r, self.unit, "print", self.show_h, self.show_v)
            fig.savefig(path, facecolor="white")
            self._done(path)

    def copy_report(self):
        QApplication.clipboard().setText(report_text(self.r, Fmt(self.unit)))
        QMessageBox.information(self, "AH Coil", "Report copied to the clipboard.")


def main():
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("AHCoil.App")
        except Exception:
            pass
    app = QApplication(sys.argv)
    app.setApplicationName("AH Coil")
    app.setOrganizationName("AH Coil")
    font = QFont()
    font.setFamilies(FONT_FAMILIES)
    font.setPointSizeF(10.5)
    app.setFont(font)
    app.setStyle("Fusion")
    app.setStyleSheet(theme.QSS)
    app.setWindowIcon(logo_icon())
    win = MainWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
