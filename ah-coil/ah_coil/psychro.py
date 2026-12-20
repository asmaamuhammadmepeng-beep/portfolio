"""Moist-air properties (ASHRAE Handbook - Fundamentals, SI).

Units: temperature degC, pressure kPa, humidity ratio kg/kg dry air,
enthalpy kJ/kg dry air, specific volume m3/kg dry air.
"""
from __future__ import annotations

import math


def pws(t: float) -> float:
    """Saturation vapour pressure (kPa), Hyland-Wexler."""
    T = t + 273.15
    if t >= 0:
        ln = (-5.8002206e3 / T + 1.3914993 - 4.8640239e-2 * T + 4.1764768e-5 * T * T
              - 1.4452093e-8 * T ** 3 + 6.5459673 * math.log(T))
    else:
        ln = (-5.6745359e3 / T + 6.3925247 - 9.677843e-3 * T + 6.2215701e-7 * T * T
              + 2.0747825e-9 * T ** 3 - 9.484024e-13 * T ** 4 + 4.1635019 * math.log(T))
    return math.exp(ln) / 1000.0


def w_from_pw(pw: float, p: float) -> float:
    return 0.621945 * pw / (p - pw)


def w_sat(t: float, p: float) -> float:
    return w_from_pw(pws(t), p)


def w_from_rh(t: float, rh: float, p: float) -> float:
    """rh as a fraction 0..1."""
    return w_from_pw(rh * pws(t), p)


def pw_from_w(w: float, p: float) -> float:
    return w * p / (0.621945 + w)


def rh_of(t: float, w: float, p: float) -> float:
    return pw_from_w(w, p) / pws(t)


def h_of(t: float, w: float) -> float:
    return 1.006 * t + w * (2501 + 1.86 * t)


def t_from_hw(h: float, w: float) -> float:
    return (h - 2501 * w) / (1.006 + 1.86 * w)


def v_of(t: float, w: float, p: float) -> float:
    return 0.287042 * (t + 273.15) * (1 + 1.607858 * w) / p


def cp_moist(w: float) -> float:
    return 1.006 + 1.86 * w


def w_from_wb(t: float, twb: float, p: float) -> float:
    ws = w_sat(twb, p)
    if twb >= 0:
        return ((2501 - 2.326 * twb) * ws - 1.006 * (t - twb)) / (2501 + 1.86 * t - 4.186 * twb)
    return ((2830 - 0.24 * twb) * ws - 1.006 * (t - twb)) / (2830 + 1.86 * t - 2.1 * twb)


def bisect(f, a: float, b: float, n: int = 70) -> float:
    fa = f(a)
    for _ in range(n):
        m = (a + b) / 2
        fm = f(m)
        if (fm > 0) == (fa > 0):
            a, fa = m, fm
        else:
            b = m
    return (a + b) / 2


def wb_of(t: float, w: float, p: float) -> float:
    return bisect(lambda x: w_from_wb(t, x, p) - w, -40, t)


def dp_of(w: float, p: float) -> float:
    pw = pw_from_w(w, p)
    if pw <= 0:
        return -60.0
    return bisect(lambda x: pws(x) - pw, -60, 100)


def pressure_at(elev_m: float) -> float:
    """Standard barometric pressure (kPa) at elevation (m)."""
    return 101.325 * (1 - 2.25577e-5 * elev_m) ** 5.2559


# IP helpers for display
def h_ip(t_c: float, w: float) -> float:
    f = t_c * 1.8 + 32
    return 0.240 * f + w * (1061 + 0.444 * f)
