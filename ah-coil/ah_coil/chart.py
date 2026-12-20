"""Psychrometric chart with the process lines (matplotlib).

draw_chart() works on any Figure, so the same drawing serves the app
(dark theme) and the PDF / Excel reports (print theme).
"""
from __future__ import annotations

import numpy as np
from matplotlib.figure import Figure

from . import psychro as ps
from .engine import Result
from .units import to_disp, to_si, label

THEMES = {
    "dark": dict(bg="none", ink="#eef0ff", mut="#a9add8", grid=(1, 1, 1, 0.07), rh=(1, 1, 1, 0.28),
                 hl=(1, 1, 1, 0.14), sat="#ffffff", oa="#ff5c7a", room="#7fd3ff", mix="#ffc46b",
                 coil="#8b7bff", reheat="#ff9f43", adp="#c4b5ff", ring="#1b1a4a"),
    "print": dict(bg="#ffffff", ink="#101225", mut="#555b7a", grid=(0, 0, 0, 0.08), rh=(0.2, 0.25, 0.4, 0.45),
                  hl=(0.2, 0.25, 0.4, 0.22), sat="#101225", oa="#d7263d", room="#0b7a9e", mix="#c77d00",
                  coil="#5b3fe0", reheat="#e06c00", adp="#5b3fe0", ring="#ffffff"),
}
POINT_COLOR = {"oa": "oa", "room": "room", "ret": "room", "mix": "mix", "fan": "mix", "off": "coil",
               "rh": "reheat", "sup": "room"}


def chart_limits(r: Result, sys: str):
    t0 = 0.0 if sys == "SI" else to_si("T", "IP", 30)
    tmax = max(s.t for s in r.states)
    t1 = max(50.0 if sys == "SI" else to_si("T", "IP", 120), tmax + 3)
    wmax = max(0.030, max(s.w for s in r.states) * 1.15)
    return t0, t1, wmax


def draw_chart(fig: Figure, r: Result, sys: str = "SI", theme: str = "dark",  # noqa: C901
               show_h: bool = True, show_v: bool = True):
    th = THEMES[theme]
    P = r.p
    fig.clear()
    fig.patch.set_facecolor(th["bg"])
    ax = fig.add_subplot(111)
    ax.set_facecolor(th["bg"])
    wi, hi = fig.get_size_inches()
    fig.subplots_adjust(left=0.3 / wi, right=1 - 0.78 / wi, top=1 - 0.12 / hi, bottom=0.55 / hi)

    X = lambda t: to_disp("T", sys, t)  # noqa: E731
    Y = (lambda w: w * 1000) if sys == "SI" else (lambda w: w * 7000)  # noqa: E731
    t0, t1, wmax = chart_limits(r, sys)
    ax.set_xlim(X(t0), X(t1))
    ax.set_ylim(0, Y(wmax))

    # grid lines that stop at the saturation curve
    step = 5 if sys == "SI" else 10
    first = np.ceil(X(t0) / step) * step
    for d in np.arange(first, X(t1) + 1e-6, step):
        t = to_si("T", sys, d)
        ax.plot([d, d], [0, min(Y(ps.w_sat(t, P)), Y(wmax))], color=th["grid"], lw=0.8, zorder=1)
    wstep = 0.002 if sys == "SI" else 20 / 7000
    for w in np.arange(wstep, wmax + 1e-9, wstep):
        ax.plot([X(max(ps.dp_of(w, P), t0)), X(t1)], [Y(w), Y(w)], color=th["grid"], lw=0.8, zorder=1)

    tt = np.linspace(t0, t1, 240)
    # enthalpy lines
    if show_h:
        hs = range(10, 170, 10) if sys == "SI" else range(10, 75, 5)
        hfun = (lambda t, w: ps.h_of(t, w)) if sys == "SI" else (lambda t, w: ps.h_ip(t, w))
        for hv in hs:
            try:
                tsat = ps.bisect(lambda x: hfun(x, ps.w_sat(x, P)) - hv, -30, 90)
            except (OverflowError, ValueError):
                continue
            wi = min(ps.w_sat(tsat, P), wmax * 1.2)
            ws = np.linspace(0, wi, 20)
            if sys == "SI":
                ts = (hv - 2501 * ws) / (1.006 + 1.86 * ws)
            else:
                ts = ((hv - 1061 * ws) / (0.240 + 0.444 * ws) - 32) / 1.8
            ax.plot(X(ts), Y(ws), color=th["hl"], lw=0.8, zorder=1)
            if t0 + 1 < tsat < t1 - 3 and ps.w_sat(tsat, P) < wmax * 0.95:
                ax.text(X(tsat) - 0.4, Y(ps.w_sat(tsat, P)) + Y(wmax) * 0.008, str(hv), fontsize=7.5,
                        color=th["mut"], ha="right", va="bottom", zorder=2)
    # specific volume lines
    if show_v:
        vs = [0.80, 0.85, 0.90, 0.95, 1.00, 1.05] if sys == "SI" else [13, 13.5, 14, 14.5, 15, 15.5, 16, 16.5]
        for v0 in vs:
            vv = v0 if sys == "SI" else v0 / 16.0185
            tv = lambda w: vv * P / (0.287042 * (1 + 1.607858 * w)) - 273.15  # noqa: E731
            if not (t0 < tv(0) < t1):
                continue
            wi = ps.bisect(lambda w: w - ps.w_sat(tv(w), P), 0, 0.2)
            ws = np.linspace(0, min(wi, wmax), 12)
            ax.plot(X(np.array([tv(w) for w in ws])), Y(ws), color=th["hl"], lw=0.8, ls=(0, (4, 3)), zorder=1)
            ax.text(X(tv(0)) + 0.3, Y(wmax) * 0.012, f"{v0:g}", fontsize=7, color=th["mut"], zorder=2)

    # RH curves and saturation
    last_x = []
    for rh in range(10, 100, 10):
        ws = np.array([ps.w_from_rh(t, rh / 100, P) for t in tt])
        ax.plot(X(tt), Y(ws), color=th["rh"], lw=0.9, zorder=2)
        inside = np.where(ws <= wmax * 0.96)[0]
        if len(inside):
            k = inside[-1]
            xl, yl = X(tt[k]), Y(ws[k])
            if all(abs(xl - q) > (X(t1) - X(t0)) * 0.035 for q in last_x):
                last_x.append(xl)
                ax.text(xl - 0.3, yl, f"{rh}%", fontsize=7.5, color=th["mut"], ha="right", va="bottom", zorder=3)
    wsat = np.array([ps.w_sat(t, P) for t in tt])
    ax.plot(X(tt), Y(wsat), color=th["sat"], lw=2.0, zorder=3)

    # process
    S = {s.key: s for s in r.states}

    def seg(a, b, col, lw=2.4, ls="-", z=5):
        if a and b:
            ax.plot([X(a.t), X(b.t)], [Y(a.w), Y(b.w)], color=col, lw=lw, ls=ls, zorder=z,
                    solid_capstyle="round")

    # room SHR line from the room point to saturation
    if r.mode == "design" and r.t_room - r.ts > 0.01:
        sl = (r.w_room - r.w_off) / (r.t_room - r.ts)
        g = lambda t: r.w_room + sl * (t - r.t_room) - ps.w_sat(t, P)  # noqa: E731
        tend = r.ts - 6
        t = r.ts
        while t > r.ts - 25:
            if g(t) >= 0:
                tend = ps.bisect(g, t, t + 0.1)
                break
            tend = t
            t -= 0.1
        ax.plot([X(r.t_room), X(tend)], [Y(r.w_room), Y(r.w_room + sl * (tend - r.t_room))],
                color=th["room"], lw=1.2, ls=(0, (1.5, 3)), zorder=4)
    ret = S.get("ret") or S.get("room")
    mix, onc, off = S.get("mix"), S.get("fan") or S.get("mix") or S.get("ret"), S.get("off")
    seg(S.get("oa"), mix, th["oa"])
    seg(ret, mix, th["room"])
    seg(S.get("room"), S.get("ret"), th["room"])
    seg(mix, S.get("fan"), th["mix"])
    seg(onc, off, th["coil"], lw=4.2, z=6)
    if r.adp is not None:
        wa = ps.w_sat(r.adp, P)
        ax.plot([X(off.t), X(r.adp)], [Y(off.w), Y(wa)], color=th["coil"], lw=1.3, ls=(0, (4, 3)), zorder=5)
        ax.plot([X(r.adp)], [Y(wa)], marker="D", ms=8, color=th["adp"], zorder=7)
        ax.text(X(r.adp) - 0.8, Y(wa) + Y(wmax) * 0.02, f"ADP {X(r.adp):.1f}{label('T', sys)}", fontsize=9,
                color=th["adp"], ha="right", fontweight="bold", zorder=7)
    seg(off, S.get("rh"), th["reheat"])
    seg(S.get("rh") or off, S.get("sup"), th["mix"])
    seg(S.get("sup") or S.get("rh") or off, S.get("room"), th["room"], lw=1.3, ls=(0, (6, 3)), z=4)

    # numbered points, nudged apart where they coincide
    xs, ys = X(t1) - X(t0), Y(wmax)
    placed = []
    for s in r.states:
        x, y = X(s.t), Y(s.w)
        lx, ly = x, y
        k = 0
        while any(abs(px - lx) / xs < 0.025 and abs(py - ly) / ys < 0.045 for px, py in placed) and k < 6:
            ly += ys * 0.06
            k += 1
        placed.append((lx, ly))
        col = th[POINT_COLOR[s.key]]
        if k:
            ax.plot([x, lx], [y, ly], color=th["ink"], lw=0.8, zorder=7)
        ax.plot([x], [y], "o", ms=4, color=th["ink"], zorder=8)
        ax.plot([lx], [ly], "o", ms=17, color=col, mec=th["ring"], mew=1.8, zorder=9)
        ax.text(lx, ly, str(s.no), ha="center", va="center", fontsize=9, fontweight="bold", color="white", zorder=10)

    # axes styling
    for sp in ("top", "left"):
        ax.spines[sp].set_visible(False)
    for sp in ("bottom", "right"):
        ax.spines[sp].set_color(th["mut"])
        ax.spines[sp].set_alpha(0.5)
    ax.yaxis.tick_right()
    ax.yaxis.set_label_position("right")
    ax.tick_params(colors=th["mut"], labelsize=8.5, length=3)
    ax.set_xlabel(f"Dry-bulb temperature, {label('T', sys)}", color=th["ink"], fontsize=9.5)
    ax.set_ylabel("Humidity ratio, " + ("g/kg dry air" if sys == "SI" else "gr/lb dry air"),
                  color=th["ink"], fontsize=9.5)
    ptxt = f"{P:.2f} kPa" if sys == "SI" else f"{P * 0.2953:.2f} inHg"
    ax.text(0.01, 0.97, f"Enthalpy {'kJ/kg' if sys == 'SI' else 'Btu/lb'}  ·  p = {ptxt}", transform=ax.transAxes,
            fontsize=8.5, color=th["mut"], va="top")
    return ax
