"""Unit conversion, formatting, design checks and the text report."""
from __future__ import annotations

from . import psychro as ps
from .engine import Result, tons

# kind -> {system: (label, from_si, to_si)}
U = {
    "T": {"SI": ("°C", lambda x: x, lambda x: x), "IP": ("°F", lambda x: x * 1.8 + 32, lambda x: (x - 32) / 1.8)},
    "dT": {"SI": ("K", lambda x: x, lambda x: x), "IP": ("°F", lambda x: x * 1.8, lambda x: x / 1.8)},
    "Q": {"SI": ("kW", lambda x: x, lambda x: x), "IP": ("BTU/h", lambda x: x * 3412.14, lambda x: x / 3412.14)},
    "V": {"SI": ("L/s", lambda x: x, lambda x: x), "IP": ("CFM", lambda x: x * 2.11888, lambda x: x / 2.11888)},
    "L": {"SI": ("m", lambda x: x, lambda x: x), "IP": ("ft", lambda x: x * 3.28084, lambda x: x / 3.28084)},
    "vel": {"SI": ("m/s", lambda x: x, lambda x: x), "IP": ("fpm", lambda x: x * 196.85, lambda x: x / 196.85)},
    "p": {"SI": ("%", lambda x: x, lambda x: x), "IP": ("%", lambda x: x, lambda x: x)},
}

# input id -> kind
FIELDS = {
    "elev": "L", "oaDB": "T", "oaWB": "T", "rmDB": "T", "rmRH": "p", "qs": "Q", "ql": "Q",
    "supV": "V", "supDT": "dT", "oaV": "V", "retDT": "dT", "fanDT": "dT", "ewt": "T",
    "lwt": "T", "adpMin": "T", "fv": "vel", "maxRH": "p", "sst": "T", "tcond": "T",
}


def label(kind, sys):
    return U[kind][sys][0]


def to_disp(kind, sys, x):
    return U[kind][sys][1](x)


def to_si(kind, sys, x):
    return U[kind][sys][2](x)


def decimals(kind, sys):
    if kind in ("V", "L") or (sys == "IP" and kind in ("Q", "vel")):
        return 0
    return 1


def n(x, d=1):
    if x is None:
        return "—"
    return f"{x:,.{d}f}"


class Fmt:
    def __init__(self, sys="SI"):
        self.sys = sys

    def T(self, t):
        return f"{n(to_disp('T', self.sys, t), 1)} {label('T', self.sys)}" if t is not None else "—"

    def dT(self, t):
        return f"{n(to_disp('dT', self.sys, t), 1)} {label('dT', self.sys)}"

    def W(self, w):
        return f"{n(w * 1000, 2)} g/kg" if self.sys == "SI" else f"{n(w * 7000, 1)} gr/lb"

    def h(self, t, w):
        return f"{n(ps.h_of(t, w), 1)} kJ/kg" if self.sys == "SI" else f"{n(ps.h_ip(t, w), 2)} Btu/lb"

    def dh(self, dh):
        return f"{n(dh, 1)} kJ/kg" if self.sys == "SI" else f"{n(dh / 2.326, 2)} Btu/lb"

    def v(self, v):
        return f"{n(v, 3)} m³/kg" if self.sys == "SI" else f"{n(v * 16.0185, 2)} ft³/lb"

    def Q(self, q):
        return f"{n(q, 1)} kW" if self.sys == "SI" else f"{n(q * 3412.14, 0)} BTU/h"

    def Qbig(self, q):
        """Headline value and unit."""
        return (n(q, 1), "kW") if self.sys == "SI" else (n(q * 3.41214, 1), "MBH")

    def flow(self, ls):
        return f"{n(ls, 0)} L/s ({n(ls * 3.6, 0)} m³/h)" if self.sys == "SI" else f"{n(ls * 2.11888, 0)} CFM"

    def area(self, a):
        return f"{n(a, 2)} m²" if self.sys == "SI" else f"{n(a * 10.7639, 1)} ft²"

    def water(self, ls):
        return f"{n(ls, 2)} L/s" if self.sys == "SI" else f"{n(ls * 15.8503, 1)} GPM"

    def cond(self, kgs):
        return f"{n(kgs * 3600, 1)} L/h" if self.sys == "SI" else f"{n(kgs * 3600 * 0.264172, 2)} gal/h"

    def P(self, p):
        return f"{n(p, 2)} kPa" if self.sys == "SI" else f"{n(p * 0.14504, 2)} psia"

    def vel(self, v):
        return f"{n(to_disp('vel', self.sys, v), 1 if self.sys == 'SI' else 0)} {label('vel', self.sys)}"


def selection_rows(r: Result, f: Fmt):
    i = r.inputs
    rule = (f"{n(1.2 * r.vs / 1000 * r.dh, 1)} kW" if f.sys == "SI"
            else f"{n(4.5 * r.vs * 2.11888 * r.dh / 2.326, 0)} BTU/h")
    return [
        ("Barometric pressure", f.P(r.p)),
        ("Supply airflow", f.flow(r.vs)),
        ("Outdoor airflow", f"{f.flow(r.voa)} · {n(r.moa / r.m * 100, 0)}%"),
        ("Dry-air mass flow", f"{n(r.m, 3)} kg/s" if f.sys == "SI" else f"{n(r.m * 7936.64, 0)} lb/h"),
        ("Air density at coil exit", f"{n(r.rho, 3)} kg/m³" if f.sys == "SI" else f"{n(r.rho * 0.062428, 4)} lb/ft³"),
        ("Entering coil", f"{f.T(r.t_on)} DB / {f.T(ps.wb_of(r.t_on, r.w_on, r.p))} WB"),
        ("Leaving coil", f"{f.T(r.t_off)} DB / {f.T(ps.wb_of(r.t_off, r.w_off, r.p))} WB"),
        ("Enthalpy drop Δh", f.dh(r.dh)),
        ("Total capacity", f"{f.Q(r.qt)} · {n(tons(r.qt), 1)} TR"),
        ("Sensible capacity", f.Q(r.qs)),
        ("Latent capacity", f.Q(r.ql)),
        ("Rule of thumb " + ("1.2·V·Δh" if f.sys == "SI" else "4.5·CFM·Δh"), rule),
        ("Supply temperature", f.T(r.ts)),
        ("Reheat", f.Q(r.reheat) if r.reheat > 0 else "none"),
        ("Condensate", f.cond(r.cond)),
        *([("Chilled water flow", f"{f.water(r.water)} at {f.dT(r.dtw)}")] if not r.dx else [
            ("Refrigerant", r.dx["refrigerant"]),
            ("Saturated suction / condensing", f"{f.T(r.dx['sst'])} / {f.T(r.dx['tcond'])}"),
            ("ADP − suction approach", f.dT(r.dx["approach"]) if r.dx["approach"] is not None else "—"),
            ("Est. compressor power", f"{f.Q(r.dx['comp'])} (COP {n(r.dx['cop'], 2)}, EER {n(r.dx['eer'], 1)})"),
            ("Est. condenser heat rejection", f.Q(r.dx["rejection"]))]),
        ("Airflow through coil", f.flow(r.v_coil * 1000)),
        ("Required face area", f"{f.area(r.face)} at {f.vel(i['fv'])}"),
    ]


def checks(r: Result, f: Fmt):
    """List of (level, text); level in ok / warn / bad / info."""
    i = r.inputs
    C = []
    if r.clamp:
        C.append(("bad", f"The supply point from these loads sits above {n(i['maxRH'], 0)}% RH, so no coil can "
                         f"deliver it. Off-coil is capped at {n(i['maxRH'], 0)}% RH, which over-dries the room. "
                         "Raise the airflow or the supply temperature."))
    else:
        C.append(("ok", f"Off-coil RH is {n(ps.rh_of(r.t_off, r.w_off, r.p) * 100, 0)}%, within the "
                        f"{n(i['maxRH'], 0)}% limit."))
    if r.dry:
        C.append(("info", "The coil is dry: the mixed air already holds less moisture than the supply needs, so the "
                          "coil does sensible cooling only and the room will run below the RH set point."))
    if r.adp is None:
        C.append(("bad", "The coil line never reaches the saturation curve, so there is no apparatus dew point. The "
                         "latent load is too high for this airflow: add reheat, pre-treat the outdoor air or use a "
                         "dedicated dehumidification system."))
    elif r.adp < i["adpMin"]:
        C.append(("bad", f"ADP {f.T(r.adp)} is below the lowest practical ADP of {f.T(i['adpMin'])}. Use colder "
                         "chilled water, a dedicated outdoor-air unit or desiccant dehumidification."))
    elif r.dx:
        a = r.adp - i["sst"]
        C.append(("ok" if a >= 3 else "bad",
                  f"ADP {f.T(r.adp)} is {f.dT(a)} above the saturated suction temperature {f.T(i['sst'])}. " +
                  ("A DX coil needs about 3 K (5 °F) or more; this is achievable." if a >= 3 else
                   "A DX coil needs about 3 K (5 °F) or more: lower the suction temperature or reduce the latent load.")))
    else:
        C.append(("ok", f"ADP {f.T(r.adp)} is above the lowest practical ADP ({f.T(i['adpMin'])}) and "
                        f"{f.dT(r.adp - i['ewt'])} above the entering chilled water."))
    if r.bf is not None:
        lvl = "warn" if r.bf < 0.03 or r.bf > 0.3 else "ok"
        C.append((lvl, f"Bypass factor {n(r.bf, 2)}. Typical cooling coils run about 0.05–0.20 "
                       "(deeper coils have lower bypass)."))
    d = abs(r.cshr - r.rshr)
    C.append(("ok" if d <= 0.05 else "info",
              f"Coil SHR {n(r.cshr, 2)} vs room SHR {n(r.rshr, 2)} (difference {n(d, 2)}). " +
              ("Within ±0.05." if d <= 0.05 else
               "The gap is the outdoor-air latent load; size the coil for the coil SHR.")))
    if r.reheat > 0:
        C.append(("warn", f"Reheat of {f.Q(r.reheat)} is needed: the coil cools to {f.T(r.t_off)} to reach the "
                          f"moisture target, then the air is reheated to {f.T(r.t_leave)}."))
    fv = i["fv"]
    C.append(("bad" if fv > 2.75 else "warn" if fv > 2.5 else "ok",
              f"Face velocity {f.vel(fv)}: " +
              ("above about 2.5 m/s (500 fpm), condensate can be carried off the fins."
               if fv > 2.5 else "at or below 2.5 m/s (500 fpm), condensate carryover is unlikely.")))
    if r.dx:
        C.append(("info", f"DX compressor power and heat rejection are estimates (COP at 45% of Carnot between "
                          f"{f.T(r.dx['sst'])} suction and {f.T(r.dx['tcond'])} condensing). Confirm with the "
                          f"manufacturer's {r.dx['refrigerant']} selection data."))
        if r.dx["tcond"] - i["oaDB"] < 8:
            C.append(("warn", f"Condensing temperature is only {f.dT(r.dx['tcond'] - i['oaDB'])} above the outdoor "
                              "design dry-bulb; air-cooled condensers usually need 10–15 K (18–27 °F)."))
    else:
        C.append(("warn" if r.dtw < 4 or r.dtw > 9 else "ok",
                  f"Chilled water ΔT {f.dT(r.dtw)} gives {f.water(r.water)}. " +
                  ("Typical design is 5–8 K." if f.sys == "SI" else "Typical design is 10–14 °F.")))
    if i["elev"] > 500:
        C.append(("info", f"Site elevation {n(to_disp('L', f.sys, i['elev']), 0)} {label('L', f.sys)}: air density "
                          f"is {n(r.p / 101.325 * 100, 0)}% of sea level; the rule of thumb assumes sea-level air."))
    for t in r.notes:
        C.append(("warn", t))
    return C


def report_text(r: Result, f: Fmt) -> str:
    lines = [f"AH Coil — cooling coil sizing — {r.inputs['loc']} ({f.sys})", "", "State points:"]
    for s in r.states:
        lines.append(f"{s.no}. {s.name}: DB {f.T(s.t)}, WB {f.T(s.wb)}, RH {n(s.rh * 100, 0)}%, "
                     f"W {f.W(s.w)}, h {f.h(s.t, s.w)}")
    lines.append(f"ADP: {f.T(r.adp)}, bypass factor {n(r.bf, 2)}" if r.adp is not None else "ADP: none")
    lines += ["", *[f"{a}: {b}" for a, b in selection_rows(r, f)], "", "Checks:"]
    lines += [f"- {t}" for _, t in checks(r, f)]
    return "\n".join(lines)
