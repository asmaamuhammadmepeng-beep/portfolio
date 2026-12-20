"""AH Coil badge: an original round emblem drawn with QPainter.

Silver rim, deep-navy ring with "AH COIL" set along the top arc and a frost
star at the bottom, and a centre disc split violet / ice-blue with a white
serpentine coil (the tube passes of a cooling coil).
"""
from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (QBrush, QColor, QFont, QFontMetricsF, QLinearGradient, QPainter,
                           QPainterPath, QPen, QPixmap, QIcon)

VIOLET = QColor("#7c5cff")
VIOLET_2 = QColor("#a891ff")
ICE = QColor("#4fb8ff")
ICE_2 = QColor("#a6e6ff")
NAVY = QColor("#12113a")


def paint_logo(p: QPainter, rect: QRectF, text: str = "AH COIL") -> None:
    p.save()
    p.setRenderHint(QPainter.Antialiasing)
    p.setRenderHint(QPainter.TextAntialiasing)
    s = min(rect.width(), rect.height())
    c = rect.center()
    r = s / 2

    # silver rim
    g = QLinearGradient(c.x() - r, c.y() - r, c.x() + r, c.y() + r)
    g.setColorAt(0, QColor("#f4f5ff"))
    g.setColorAt(0.5, QColor("#b9bde3"))
    g.setColorAt(1, QColor("#6f74a8"))
    p.setPen(Qt.NoPen)
    p.setBrush(QBrush(g))
    p.drawEllipse(c, r * 0.985, r * 0.985)

    # navy ring
    p.setBrush(NAVY)
    p.drawEllipse(c, r * 0.90, r * 0.90)

    # lettering along the top arc
    font = QFont()
    font.setFamilies(["Inter", "Segoe UI", "Helvetica Neue", "Arial"])
    font.setBold(True)
    font.setPixelSize(max(int(r * 0.205), 4))
    font.setLetterSpacing(QFont.PercentageSpacing, 112)
    p.setFont(font)
    fm = QFontMetricsF(font)
    rt = r * 0.745 - fm.ascent() * 0.36   # text baseline radius
    widths = [fm.horizontalAdvance(ch) * 1.12 for ch in text]
    total = sum(widths)
    ang = -total / rt / 2
    p.setPen(QColor("#ffffff"))
    for ch, w in zip(text, widths):
        a = ang + w / 2 / rt
        p.save()
        p.translate(c)
        p.rotate(math.degrees(a))
        p.drawText(QPointF(-fm.horizontalAdvance(ch) / 2, -rt), ch)
        p.restore()
        ang += w / rt

    # frost star at the bottom of the ring
    p.save()
    p.translate(c.x(), c.y() + r * 0.745)
    pen = QPen(QColor("#cfd6ff"), max(r * 0.028, 1), Qt.SolidLine, Qt.RoundCap)
    p.setPen(pen)
    k = r * 0.085
    for i in range(3):
        p.save()
        p.rotate(i * 60)
        p.drawLine(QPointF(0, -k), QPointF(0, k))
        p.restore()
    p.restore()

    # centre disc, split on the diagonal
    ri = r * 0.565
    disc = QPainterPath()
    disc.addEllipse(c, ri, ri)
    p.setPen(QPen(QColor("#dfe3ff"), max(r * 0.022, 1)))
    p.setBrush(Qt.NoBrush)
    p.drawEllipse(c, ri + r * 0.012, ri + r * 0.012)
    p.save()
    p.setClipPath(disc)
    gv = QLinearGradient(c.x() - ri, c.y() - ri, c.x(), c.y())
    gv.setColorAt(0, VIOLET_2)
    gv.setColorAt(1, VIOLET)
    gi = QLinearGradient(c.x(), c.y(), c.x() + ri, c.y() + ri)
    gi.setColorAt(0, ICE)
    gi.setColorAt(1, ICE_2)
    p.setPen(Qt.NoPen)
    upper = QPainterPath()
    upper.moveTo(c.x() - ri, c.y() + ri)
    upper.lineTo(c.x() - ri, c.y() - ri)
    upper.lineTo(c.x() + ri, c.y() - ri)
    upper.closeSubpath()
    p.fillRect(QRectF(c.x() - ri, c.y() - ri, 2 * ri, 2 * ri), QBrush(gi))
    p.fillPath(upper, QBrush(gv))

    # serpentine coil
    pen = QPen(QColor("#ffffff"), r * 0.075, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)
    gap = ri * 0.42
    x0, x1 = c.x() - ri * 1.2, c.x() + ri * 0.55
    ys = [c.y() - gap, c.y(), c.y() + gap]
    path = QPainterPath(QPointF(x0, ys[0]))
    for n, y in enumerate(ys):
        right = n % 2 == 0
        path.lineTo(QPointF(x1 if right else x0 + ri * 0.75, y))
        if n < len(ys) - 1:
            bx = x1 if right else x0 + ri * 0.75
            rect_b = QRectF(bx - gap / 2, y, gap, gap)
            if right:
                path.arcTo(rect_b, 90, -180)
            else:
                path.arcTo(rect_b, 90, 180)
    path.lineTo(QPointF(c.x() + ri * 1.2, ys[-1]))
    p.drawPath(path)
    p.restore()
    p.restore()


def logo_pixmap(size: int, dpr: float = 1.0) -> QPixmap:
    pm = QPixmap(int(size * dpr), int(size * dpr))
    pm.setDevicePixelRatio(dpr)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    paint_logo(p, QRectF(0, 0, size, size))
    p.end()
    return pm


def logo_icon() -> QIcon:
    ic = QIcon()
    for s in (16, 24, 32, 48, 64, 128, 256):
        ic.addPixmap(logo_pixmap(s))
    return ic
