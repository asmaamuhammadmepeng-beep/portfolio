"""Cooling-coil sizing from the psychrometric process (SI internally)."""
from __future__ import annotations

from dataclasses import dataclass, field

from . import psychro as ps

# Approximate 0.4% cooling design: (name, region, elevation m, DB degC, MCWB degC).
# Confirm against ASHRAE Handbook climatic data or local code before final selection.
CITIES = [
    ("Riyadh", "Saudi Arabia", 612, 45.0, 19.4),
    ("Jeddah", "Saudi Arabia", 17, 41.8, 25.2),
    ("Dammam", "Saudi Arabia", 22, 46.0, 21.5),
    ("Makkah", "Saudi Arabia", 240, 45.5, 22.5),
    ("Madinah", "Saudi Arabia", 631, 45.4, 18.5),
    ("Jubail", "Saudi Arabia", 5, 44.5, 23.5),
    ("Tabuk", "Saudi Arabia", 776, 41.5, 18.0),
    ("Abha", "Saudi Arabia", 2090, 32.5, 16.0),
    ("Dubai", "Middle East", 5, 43.5, 23.5),
    ("Abu Dhabi", "Middle East", 27, 45.5, 23.5),
    ("Doha", "Middle East", 10, 45.0, 23.0),
    ("Kuwait City", "Middle East", 55, 48.5, 20.5),
    ("Muscat", "Middle East", 15, 44.0, 25.0),
    ("Manama", "Middle East", 2, 40.5, 26.5),
    ("Amman", "Middle East", 780, 35.5, 19.0),
    ("Cairo", "Middle East", 74, 38.5, 21.0),
    ("Baghdad", "Middle East", 34, 48.5, 21.5),
    ("Phoenix, AZ", "USA", 337, 43.5, 21.0),
    ("Las Vegas, NV", "USA", 665, 43.0, 19.5),
    ("Houston, TX", "USA", 30, 36.5, 25.0),
    ("Dallas, TX", "USA", 171, 38.0, 23.5),
    ("Miami, FL", "USA", 3, 34.0, 25.5),
    ("Atlanta, GA", "USA", 308, 34.5, 23.5),
    ("New York, NY", "USA", 7, 33.5, 23.5),
    ("Chicago, IL", "USA", 205, 33.5, 23.5),
    ("Denver, CO", "USA", 1655, 34.5, 15.5),
    ("Los Angeles, CA", "USA", 30, 31.5, 19.5),
]

DEFAULTS = dict(
    loc="Jeddah", elev=17.0, oaDB=41.8, oaWB=25.2, rmDB=24.0, rmRH=50.0,
    qs=70.0, ql=15.0, flowMode="given", supV=6000.0, supDT=11.0, oaV=1200.0,
    retDT=1.0, fanDT=1.0, fanPos="draw", ewt=6.7, lwt=12.2, adpMin=8.0,
    fv=2.5, maxRH=95.0, reheat="auto", refrigerant="R410A",
    coilType="chw", sst=7.0, tcond=52.0,
    # unit-rating check (manufacturer data)
    mode="design", onDB=26.67, onWB=19.44, ratedQt=78.07, ratedQs=57.62, ratedFan=2.75, powerIn=0.0, face=0.0,
)

# Built-in examples. LG values from the AK-Q320LC00 engineering data book (capacity table, 25RT English,
# 9,200 CFM, 80 °F DB / 67 °F WB entering, 114.8 °F (46 °C) outdoor; fan heat at 0.4 in.Aq ESP) and the
# TUV Rheinland report KR232JQ4 001 (T3 condition, net capacity).
EXAMPLES = {
    "Jeddah office — design from room loads": {},
    "LG AK-Q320LC00 — catalogue at 46 °C, 9,200 CFM, 80/67 °F": dict(
        mode="rating", loc="custom", elev=0.0, oaDB=46.0, oaWB=24.0, onDB=26.667, onWB=19.444,
        supV=4341.9, ratedQt=78.07, ratedQs=57.62, ratedFan=2.751, powerIn=39.38, face=2.01,
        coilType="dx", refrigerant="R410A", sst=7.0, tcond=60.0, fanPos="draw"),
    "LG AK-Q320LC00 — TÜV T3 test 29/19 °C, 46 °C (net)": dict(
        mode="rating", loc="custom", elev=0.0, oaDB=46.03, oaWB=24.0, onDB=28.98, onWB=18.99,
        supV=4350.0, ratedQt=73.73, ratedQs=67.76, ratedFan=0.0, powerIn=37.217, face=2.01,
        coilType="dx", refrigerant="R410A", sst=7.0, tcond=60.0, fanPos="draw"),
}

REFRIGERANTS = ["R410A", "R32", "R454B", "R407C", "R134a", "R22"]
DX_APPROACH = 3.0     # minimum ADP above saturated suction temperature, K
CARNOT_FRACTION = 0.45  # typical packaged DX efficiency relative to Carnot


@dataclass
class State:
    key: str
    name: str
    t: float
    w: float
    rh: float
    h: float
    v: float
    wb: float
    dp: float
    no: int = 0


@dataclass
class Result:
    inputs: dict
    p: float
    m: float
    moa: float
    vs: float          # supply airflow L/s
    voa: float         # outdoor airflow L/s
    states: list
    qt: float
    qs: float
    ql: float
    adp: float | None
    bf: float | None
    reheat: float
    dry: bool
    clamp: bool
    ts: float
    t_leave: float
    t_on: float
    w_on: float
    t_off: float
    w_off: float
    t_room: float
    w_room: float
    rshr: float
    cshr: float
    cond: float        # kg/s
    v_coil: float      # m3/s
    face: float        # m2
    water: float       # L/s
    dtw: float
    dh: float
    rho: float
    parts: list
    dx: dict | None = None
    mode: str = "design"
    fan_kw: float = 0.0
    net: float | None = None
    face_vel: float | None = None
    power: float | None = None
    notes: list = field(default_factory=list)
    checks: list = field(default_factory=list)


def _state(key, name, t, w, p):
    return State(key, name, t, w, ps.rh_of(t, w, p), ps.h_of(t, w), ps.v_of(t, w, p),
                 ps.wb_of(t, w, p), ps.dp_of(w, p))


def _adp(t1, w1, t2, w2, p):
    """Extend the coil line (on -> off) to the saturation curve."""
    if t1 - t2 < 1e-6:
        return None
    s = (w1 - w2) / (t1 - t2)

    def g(t):
        return w2 + s * (t - t2) - ps.w_sat(t, p)

    hi = t2
    if g(hi) >= 0:
        return None
    t = t2 - 0.1
    while t > -30:
        if g(t) >= 0:
            return ps.bisect(g, t, hi)
        hi = t
        t -= 0.1
    return None


def _dx(i, qt, adp, power=None):
    if i["coilType"] != "dx":
        return None
    te, tc = i["sst"] + 273.15, max(i["tcond"], i["sst"] + 5) + 273.15
    if power and power > 0:
        cop, comp, est = qt / power, power, False
    else:
        cop = CARNOT_FRACTION * te / (tc - te)
        comp, est = qt / cop, True
    return dict(sst=i["sst"], tcond=tc - 273.15, cop=cop, eer=cop * 3.412, comp=comp, estimated=est,
                rejection=qt + comp, approach=(adp - i["sst"]) if adp is not None else None,
                refrigerant=i.get("refrigerant", "R410A"))


def calculate_rating(i: dict) -> Result:
    """Check a manufacturer's coil rating: entering air + airflow + gross total/sensible capacity."""
    p = ps.pressure_at(i["elev"])
    notes = []
    t_on = i["onDB"]
    w_on = ps.w_from_wb(t_on, min(i["onWB"], t_on), p)
    vs = max(i["supV"], 1.0)
    m = vs / 1000 / ps.v_of(t_on, w_on, p)
    qt = max(i["ratedQt"], 0.01)
    qs = min(max(i["ratedQs"], 0.0), qt)
    t_off = t_on - qs / (m * ps.cp_moist(w_on))
    h_off = ps.h_of(t_on, w_on) - qt / m
    w_off = (h_off - 1.006 * t_off) / (2501 + 1.86 * t_off)
    clamp = False
    if w_off > ps.w_sat(t_off, p):
        clamp = True
        w_off = ps.w_sat(t_off, p)
        notes.append("The rated sensible/total split puts the leaving air above saturation; the data are not "
                     "consistent with this airflow and entering condition.")
    w_off = min(w_off, w_on)
    dry = w_off >= w_on - 1e-7
    adp = _adp(t_on, w_on, t_off, w_off, p)
    bf = (t_off - adp) / (t_on - adp) if adp is not None else None
    fan = max(i["ratedFan"], 0.0)
    t_sup = t_off + fan / (m * ps.cp_moist(w_off))
    S = [_state("ret", "Entering coil (return air)", t_on, w_on, p), _state("off", "Off-coil", t_off, w_off, p)]
    if fan > 0.001:
        S.append(_state("sup", "Supply (after fan heat)", t_sup, w_off, p))
    else:
        S[-1].name += " = supply"
    for n_, s_ in enumerate(S, 1):
        s_.no = n_
    v_coil = m * ps.v_of(t_off, w_off, p)
    face = i["face"] if i["face"] > 0 else v_coil / max(i["fv"], 0.1)
    ql = qt - qs
    cshr = qs / qt
    return Result(
        inputs=i, p=p, m=m, moa=0.0, vs=vs, voa=0.0, states=S, qt=qt, qs=qs, ql=ql, adp=adp, bf=bf, reheat=0.0,
        dry=dry, clamp=clamp, ts=t_sup, t_leave=t_off, t_on=t_on, w_on=w_on, t_off=t_off, w_off=w_off,
        t_room=t_on, w_room=w_on, rshr=cshr, cshr=cshr, cond=m * max(w_on - w_off, 0), v_coil=v_coil, face=face,
        water=qt / (4.186 * max(i["lwt"] - i["ewt"], 0.1)), dtw=max(i["lwt"] - i["ewt"], 0.1),
        dh=ps.h_of(t_on, w_on) - ps.h_of(t_off, w_off), rho=1 / ps.v_of(t_off, w_off, p),
        parts=[x for x in [("Gross sensible", qs), ("Gross latent", ql), ("Fan heat (deducted)", -fan)]
               if abs(x[1]) > 0.005],
        dx=_dx(i, qt, adp, i["powerIn"]), mode="rating", fan_kw=fan, net=qt - fan,
        face_vel=v_coil / face, power=i["powerIn"] if i["powerIn"] > 0 else None, notes=notes)


def calculate(inp: dict) -> Result:
    i = {**DEFAULTS, **inp}
    if i.get("mode") == "rating":
        return calculate_rating(i)
    p = ps.pressure_at(i["elev"])
    notes = []
    w_oa = ps.w_from_wb(i["oaDB"], min(i["oaWB"], i["oaDB"]), p)
    w_r = ps.w_from_rh(i["rmDB"], min(i["rmRH"], 100) / 100, p)
    tr = i["rmDB"]
    tret = tr + i["retDT"]
    hfg = 2501 + 1.86 * tr

    if i["flowMode"] == "dt":
        dT = max(i["supDT"], 0.5)
        ts = tr - dT
        m = i["qs"] / (ps.cp_moist(w_r) * dT)
        ws = w_r - i["ql"] / (m * hfg)
        vs = m * ps.v_of(ts, ws, p) * 1000
    else:
        vs = max(i["supV"], 1.0)
        v = ps.v_of(13, w_r, p)
        for _ in range(8):
            m = vs / 1000 / v
            ws = w_r - i["ql"] / (m * hfg)
            ts = tr - i["qs"] / (m * ps.cp_moist(ws))
            v = ps.v_of(ts, ws, p)

    v_oa = ps.v_of(i["oaDB"], w_oa, p)
    moa = max(i["oaV"], 0) / 1000 / v_oa
    if moa > m:
        moa = m
        notes.append("Outdoor airflow exceeds supply airflow; treated as 100% outdoor air.")
    mra = m - moa
    h_oa = ps.h_of(i["oaDB"], w_oa)
    h_ret = ps.h_of(tret, w_r)
    wm = (moa * w_oa + mra * w_r) / m
    hm = (moa * h_oa + mra * h_ret) / m
    tm = ps.t_from_hw(hm, wm)

    blow = i["fanPos"] == "blow"
    max_rh = min(max(i["maxRH"], 50), 100) / 100
    t_on = tm + i["fanDT"] if blow else tm
    w_on = wm
    t_leave = ts if blow else ts - i["fanDT"]

    w_off = ws
    dry = clamp = False
    if w_off >= w_on:
        w_off, dry = w_on, True
    w_cap = ps.w_from_rh(t_leave, max_rh, p)
    if w_off > w_cap:
        w_off, clamp = w_cap, True

    t_off = t_leave
    adp = _adp(t_on, w_on, t_off, w_off, p)
    reheat = 0.0
    if i["reheat"] == "auto" and not dry and (adp is None or adp < i["adpMin"]):
        t95 = ps.bisect(lambda x: ps.w_from_rh(x, max_rh, p) - w_off, -20, 60)
        if t95 < t_leave - 0.05:
            t_off = t95
            adp = _adp(t_on, w_on, t_off, w_off, p)
            reheat = m * ps.cp_moist(w_off) * (t_leave - t_off)

    ts_real = t_leave if blow else t_leave + i["fanDT"]
    hw = 4.186 * t_off
    qt = m * (ps.h_of(t_on, w_on) - ps.h_of(t_off, w_off)) - m * (w_on - w_off) * hw
    qs = m * ps.cp_moist((w_on + w_off) / 2) * (t_on - t_off)
    ql = qt - qs
    if ql < 0.005 * qt:
        qs, ql = qt, 0.0
    bf = (t_off - adp) / (t_on - adp) if adp is not None else None

    S = [_state("oa", "Outdoor air", i["oaDB"], w_oa, p), _state("room", "Room", tr, w_r, p)]
    if i["retDT"] > 0.001:
        S.append(_state("ret", "Return air", tret, w_r, p))
    S.append(_state("mix", "Mixed air" if blow else "Mixed air = on-coil", tm, wm, p))
    if blow and i["fanDT"] > 0.001:
        S.append(_state("fan", "After fan = on-coil", t_on, w_on, p))
    S.append(_state("off", "Off-coil", t_off, w_off, p))
    if reheat > 0:
        S.append(_state("rh", "After reheat", t_leave, w_off, p))
    if (not blow and i["fanDT"] > 0.001) or reheat > 0:
        S.append(_state("sup", "Supply to room", ts_real, w_off, p))
    else:
        S[-1].name += " = supply"
    for n, s in enumerate(S, 1):
        s.no = n

    v_coil = m * ps.v_of(t_off, w_off, p)
    dtw = max(i["lwt"] - i["ewt"], 0.1)
    rshr = i["qs"] / max(i["qs"] + i["ql"], 1e-9)
    room_tot = m * (ps.h_of(tr, w_r) - ps.h_of(ts_real, w_off))
    parts = [
        ("Room sensible", room_tot * rshr),
        ("Room latent", room_tot * (1 - rshr)),
        ("Outdoor air", moa * (h_oa - h_ret)),
        ("Return duct gain", m * (h_ret - ps.h_of(tr, w_r))),
        ("Fan and duct heat", m * ps.cp_moist(w_off) * i["fanDT"]),
        ("Reheat", reheat),
    ]
    parts = [x for x in parts if abs(x[1]) > 0.005]

    dx = _dx(i, qt, adp)

    r = Result(
        inputs=i, p=p, m=m, moa=moa, vs=vs, voa=moa * v_oa * 1000, states=S,
        qt=qt, qs=qs, ql=ql, adp=adp, bf=bf, reheat=reheat, dry=dry, clamp=clamp,
        ts=ts_real, t_leave=t_leave, t_on=t_on, w_on=w_on, t_off=t_off, w_off=w_off,
        t_room=tr, w_room=w_r, rshr=rshr, cshr=qs / qt if qt else 1.0,
        cond=m * max(w_on - w_off, 0), v_coil=v_coil, face=v_coil / max(i["fv"], 0.1),
        water=qt / (4.186 * dtw), dtw=dtw,
        dh=ps.h_of(t_on, w_on) - ps.h_of(t_off, w_off), rho=1 / ps.v_of(t_off, w_off, p),
        parts=parts, dx=dx, net=qt, face_vel=i['fv'], notes=notes,
    )
    return r


def tons(kw: float) -> float:
    return kw / 3.51685
