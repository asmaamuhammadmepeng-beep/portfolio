import math

from ah_coil import psychro as ps
from ah_coil.engine import DEFAULTS, calculate
from ah_coil.units import Fmt, checks, report_text


def test_saturation_pressure_matches_ashrae_table():
    # ASHRAE Fundamentals Table 3: pws(20 °C) = 2.3392 kPa, pws(0.01) ≈ 0.6117
    assert math.isclose(ps.pws(20), 2.3392, rel_tol=2e-4)
    assert math.isclose(ps.pws(0.01), 0.6117, rel_tol=5e-4)


def test_wet_bulb_round_trip():
    p = ps.pressure_at(0)
    w = ps.w_from_wb(35, 24, p)
    assert math.isclose(ps.wb_of(35, w, p), 24, abs_tol=1e-3)


def test_jeddah_example():
    r = calculate(DEFAULTS)
    assert math.isclose(r.qt, 135.5, abs_tol=0.2)
    assert math.isclose(r.adp, 11.1, abs_tol=0.1)
    assert math.isclose(r.bf, 0.14, abs_tol=0.01)
    # rigorous result agrees with the 1.2·V·Δh sea-level rule within 1%
    assert abs(1.2 * r.vs / 1000 * r.dh - r.qt) / r.qt < 0.01
    # load breakdown sums to the coil load within the condensate term
    assert abs(sum(v for _, v in r.parts) - r.qt) < 1.5


def test_high_latent_load_triggers_reheat():
    r = calculate({**DEFAULTS, "ql": 44})
    assert r.reheat > 0
    assert any(s.key == "rh" for s in r.states)


def test_dry_climate_gives_dry_coil():
    r = calculate({**DEFAULTS, "loc": "Riyadh", "elev": 612, "oaDB": 45, "oaWB": 19.4})
    assert r.dry and r.ql == 0


def test_dx_option():
    r = calculate({**DEFAULTS, "coilType": "dx", "sst": 7, "tcond": 52})
    assert r.dx and 2 < r.dx["cop"] < 4
    assert math.isclose(r.dx["rejection"], r.qt + r.dx["comp"])
    assert any("suction" in t for _, t in checks(r, Fmt("SI")))


def test_ip_report_text():
    txt = report_text(calculate(DEFAULTS), Fmt("IP"))
    assert "°F" in txt and "gr/lb" in txt


def test_lg_rating_example_matches_submittal():
    from ah_coil.engine import EXAMPLES
    r = calculate({**DEFAULTS, **EXAMPLES["LG AK-Q320LC00 — catalogue at 46 °C, 9,200 CFM, 80/67 °F"]})
    assert r.mode == "rating"
    assert math.isclose(r.dx["eer"], 6.76, abs_tol=0.02)          # TÜV T3 tested EER 6.76
    assert math.isclose(r.cond * 3600, 30.1, abs_tol=2.0)         # LG dehumidification rate 30.1 l/h
    assert 0.15 < r.bf < 0.25 and r.adp > r.dx["sst"] + 3
    t3 = calculate({**DEFAULTS, **EXAMPLES["LG AK-Q320LC00 — TÜV T3 test 29/19 °C, 46 °C (net)"]})
    assert abs(t3.adp - r.adp) < 0.5                              # same coil, same ADP
