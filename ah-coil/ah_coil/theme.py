"""Night-glass theme: deep navy with violet and blue glows, frosted cards."""
from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap

INK = "#eef0ff"
MUTED = "#a9add8"
VIOLET = "#8b7bff"
BLUE = "#5aa8ff"
OK, WARN, BAD, INFO = "#4fd08a", "#ffc46b", "#ff5c7a", "#a9add8"

QSS = f"""
* {{ color: {INK}; font-size: 14px; }}
QWidget#root {{ background: transparent; }}
QFrame#sidebar, QFrame#panel {{
  background: rgba(255,255,255,0.045); border: 1px solid rgba(255,255,255,0.13); border-radius: 24px; }}
QFrame#card {{
  background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 rgba(255,255,255,0.11), stop:1 rgba(255,255,255,0.035));
  border: 1px solid rgba(255,255,255,0.17); border-radius: 18px; }}
QLabel {{ background: transparent; }}
QLabel#h1 {{ font-size: 40px; font-weight: 600; }}
QLabel#sub {{ font-size: 17px; color: {MUTED}; }}
QLabel#cardTitle {{ font-size: 14px; color: #d9dbf7; }}
QLabel#cardValue {{ font-size: 28px; font-weight: 600; }}
QLabel#cardSub {{ font-size: 12.5px; color: {MUTED}; }}
QLabel#section {{ font-size: 17px; font-weight: 600; }}
QLabel#muted {{ color: {MUTED}; font-size: 12.5px; }}
QLabel#unit {{ color: {MUTED}; font-size: 12.5px; }}
QLabel#readout {{ background: rgba(10,11,40,0.82); border: 1px solid rgba(255,255,255,0.16);
  border-radius: 10px; padding: 6px 10px; font-size: 12.5px; }}
QDoubleSpinBox, QComboBox, QLineEdit {{
  background: rgba(255,255,255,0.06); border: 1px solid rgba(255,255,255,0.15); border-radius: 10px;
  padding: 6px 10px; min-height: 22px; selection-background-color: {VIOLET}; }}
QDoubleSpinBox:focus, QComboBox:focus, QLineEdit:focus {{ border: 1px solid {VIOLET}; }}
QDoubleSpinBox::up-button, QDoubleSpinBox::down-button {{ width: 0; border: 0; }}
QComboBox::drop-down {{ border: 0; width: 24px; }}
QComboBox QAbstractItemView {{ background: #1a1b48; border: 1px solid rgba(255,255,255,0.15);
  selection-background-color: #5b4bd6; outline: 0; padding: 4px; }}
QPushButton {{ background: rgba(255,255,255,0.08); border: 1px solid rgba(255,255,255,0.18);
  border-radius: 12px; padding: 9px 16px; font-weight: 600; }}
QPushButton:hover {{ background: rgba(255,255,255,0.14); }}
QPushButton#primary {{ border: 0;
  background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #7c5cff, stop:1 #5aa8ff); }}
QPushButton#primary:hover {{ background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #8d71ff, stop:1 #6fb4ff); }}
QPushButton#seg {{ border-radius: 10px; padding: 7px 16px; background: transparent; border: 0; color: {MUTED}; }}
QPushButton#seg:checked {{ background: rgba(255,255,255,0.16); color: {INK}; }}
QFrame#segBox {{ background: rgba(255,255,255,0.06); border: 1px solid rgba(255,255,255,0.14); border-radius: 12px; }}
QToolButton#nav {{ border: 0; border-radius: 12px; padding: 8px; background: transparent; }}
QToolButton#nav:hover {{ background: rgba(255,255,255,0.08); }}
QToolButton#nav:checked {{ background: rgba(255,255,255,0.16); }}
QTableWidget {{ background: transparent; border: 0; gridline-color: transparent; font-size: 13px;
  alternate-background-color: rgba(255,255,255,0.03); }}
QTableWidget::item {{ padding: 4px 8px; border-bottom: 1px solid rgba(255,255,255,0.08); }}
QHeaderView {{ background-color: transparent; border: 0; }}
QHeaderView::section:horizontal, QHeaderView::section {{
  background-color: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #5b3fe0, stop:1 #3f7fe6);
  color: #ffffff; font-weight: 600; font-size: 12.5px; border: 0; padding: 8px 10px; }}
QHeaderView::section:horizontal:first {{ border-top-left-radius: 10px; border-bottom-left-radius: 10px; }}
QHeaderView::section:horizontal:last {{ border-top-right-radius: 10px; border-bottom-right-radius: 10px; }}
QHeaderView::section:horizontal:only-one {{ border-radius: 10px; }}
QTableCornerButton::section {{ background: transparent; border: 0; }}
QScrollArea {{ background: transparent; border: 0; }}
QScrollArea > QWidget > QWidget {{ background: transparent; }}
QScrollBar:vertical {{ background: transparent; width: 8px; margin: 4px; }}
QScrollBar::handle:vertical {{ background: rgba(255,255,255,0.2); border-radius: 4px; min-height: 30px; }}
QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page {{ height: 0; background: none; }}
QScrollBar:horizontal {{ height: 0; }}
QCheckBox {{ spacing: 8px; }}
QToolTip {{ background: #1a1b48; color: {INK}; border: 1px solid rgba(255,255,255,0.2); padding: 6px; }}
QMessageBox {{ background: #15163d; }}
"""


def _icon(draw, size=26):
    ic = QIcon()
    for dpr in (1, 2):
        pm = QPixmap(size * dpr, size * dpr)
        pm.setDevicePixelRatio(dpr)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor(INK), 1.7, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(Qt.NoBrush)
        draw(p, size)
        p.end()
        ic.addPixmap(pm)
    return ic


def icon_dashboard():
    def d(p, s):
        p.setBrush(QColor(INK))
        p.setPen(Qt.NoPen)
        a = s * 0.3
        for x, y, w, h in ((0.18, 0.18, a, a * 1.35), (0.54, 0.18, a, a * 0.75),
                           (0.18, 0.62, a, a * 0.7), (0.54, 0.47, a, a * 1.2)):
            p.drawRoundedRect(QRectF(x * s, y * s, w, h), 2, 2)
    return _icon(d)


def icon_chart():
    def d(p, s):
        p.drawRoundedRect(QRectF(s * 0.16, s * 0.14, s * 0.68, s * 0.72), 3, 3)
        path = QPainterPath(QPointF(s * 0.26, s * 0.72))
        path.cubicTo(QPointF(s * 0.45, s * 0.7), QPointF(s * 0.6, s * 0.5), QPointF(s * 0.74, s * 0.26))
        p.drawPath(path)
    return _icon(d)


def icon_sliders():
    def d(p, s):
        for k, x in enumerate((0.3, 0.5, 0.7)):
            p.drawLine(QPointF(s * x, s * 0.18), QPointF(s * x, s * 0.82))
            y = (0.35, 0.62, 0.45)[k]
            p.setBrush(QColor("#1a1b48"))
            p.drawEllipse(QPointF(s * x, s * y), s * 0.07, s * 0.07)
            p.setBrush(Qt.NoBrush)
    return _icon(d)


def icon_report():
    def d(p, s):
        p.drawRoundedRect(QRectF(s * 0.22, s * 0.12, s * 0.56, s * 0.76), 3, 3)
        for k, h in enumerate((0.18, 0.3, 0.12)):
            x = s * (0.33 + k * 0.13)
            p.drawLine(QPointF(x, s * 0.74), QPointF(x, s * (0.74 - h)))
    return _icon(d)


def icon_gear():
    def d(p, s):
        c = QPointF(s / 2, s / 2)
        p.drawEllipse(c, s * 0.1, s * 0.1)
        p.drawEllipse(c, s * 0.24, s * 0.24)
        for k in range(8):
            a = k * math.pi / 4
            p.drawLine(QPointF(c.x() + math.cos(a) * s * 0.26, c.y() + math.sin(a) * s * 0.26),
                       QPointF(c.x() + math.cos(a) * s * 0.35, c.y() + math.sin(a) * s * 0.35))
    return _icon(d)


def icon_info():
    def d(p, s):
        c = QPointF(s / 2, s / 2)
        p.drawEllipse(c, s * 0.34, s * 0.34)
        p.drawLine(QPointF(s / 2, s * 0.46), QPointF(s / 2, s * 0.68))
        p.setBrush(QColor(INK))
        p.drawEllipse(QPointF(s / 2, s * 0.33), 1.2, 1.2)
    return _icon(d)


def icon_trend():
    def d(p, s):
        path = QPainterPath(QPointF(s * 0.15, s * 0.72))
        path.lineTo(QPointF(s * 0.42, s * 0.45))
        path.lineTo(QPointF(s * 0.58, s * 0.58))
        path.lineTo(QPointF(s * 0.85, s * 0.3))
        p.drawPath(path)
        p.drawLine(QPointF(s * 0.85, s * 0.3), QPointF(s * 0.68, s * 0.3))
        p.drawLine(QPointF(s * 0.85, s * 0.3), QPointF(s * 0.85, s * 0.47))
    return _icon(d, 22)


def icon_bars():
    def d(p, s):
        for k, h in enumerate((0.3, 0.55, 0.42, 0.7)):
            x = s * (0.25 + k * 0.17)
            p.drawLine(QPointF(x, s * 0.82), QPointF(x, s * (0.82 - h)))
    return _icon(d, 22)


def icon_pie():
    def d(p, s):
        r = QRectF(s * 0.18, s * 0.18, s * 0.64, s * 0.64)
        p.drawEllipse(r)
        p.setBrush(QColor(INK))
        p.drawPie(r, 0, 90 * 16)
    return _icon(d, 22)


def icon_drop():
    def d(p, s):
        path = QPainterPath(QPointF(s * 0.5, s * 0.14))
        path.cubicTo(QPointF(s * 0.5, s * 0.14), QPointF(s * 0.22, s * 0.48), QPointF(s * 0.22, s * 0.62))
        path.cubicTo(QPointF(s * 0.22, s * 0.8), QPointF(s * 0.36, s * 0.88), QPointF(s * 0.5, s * 0.88))
        path.cubicTo(QPointF(s * 0.64, s * 0.88), QPointF(s * 0.78, s * 0.8), QPointF(s * 0.78, s * 0.62))
        path.cubicTo(QPointF(s * 0.78, s * 0.48), QPointF(s * 0.5, s * 0.14), QPointF(s * 0.5, s * 0.14))
        p.drawPath(path)
    return _icon(d, 22)
