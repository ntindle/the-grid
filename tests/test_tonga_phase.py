import unittest

from grid.asos import CHANNELS, MINUTE_NS
from grid.replay import format_utc
from grid.tonga_phase import DEVELOPMENT, band, distance_m, fit, scan


def window(values, *, missing=(), absent_slot=False):
    return {"minutes": [
        {"utc_label": format_utc(i*MINUTE_NS),
         "slots": {c: {"status": "missing" if (i,c) in missing or (absent_slot and c == "PRS3") else "numeric",
                        "milli_inhg": x+j*10} for j,c in enumerate(CHANNELS)}}
        for i,x in enumerate(values)]}


class TestPressurePhase(unittest.TestCase):
    def test_step_and_partial_slots(self):
        w = window([30000]*20+[30030]*20, absent_slot=True)
        r = scan(w, 10*MINUTE_NS, 30*MINUTE_NS)
        self.assertEqual(r["selection"]["phase_utc"], format_utc(20*MINUTE_NS))
        self.assertEqual(r["trace"][20]["slot_contrast_milli_inhg"], {"PRS1":30,"PRS2":30,"PRS3":None})
        self.assertIsNone(r["trace"][0]["site_contrast_milli_inhg"])
        self.assertFalse(r["trace"][6]["in_first_pass_band"])
        self.assertEqual(len(r["trace"]),40)

    def test_gap_not_imputed(self):
        w = window([30000]*20+[30030]*20, missing=[(20,c) for c in CHANNELS])
        r = scan(w, 10*MINUTE_NS, 30*MINUTE_NS)
        self.assertIsNone(r["trace"][20]["site_contrast_milli_inhg"])
        self.assertEqual(r["selection"]["status"],"incomplete_band")
        self.assertIsNone(r["selection"]["phase_utc"])

    def test_two_fronts_and_flat(self):
        w = window([30000]*15+[30030]*15+[30059]*15)
        r = scan(w, 8*MINUTE_NS, 37*MINUTE_NS)
        self.assertEqual(r["selection"]["status"], "ambiguous")
        self.assertIn(format_utc(30*MINUTE_NS),r["selection"]["competing_labels"])
        r = scan(window([30000]*40), 10*MINUTE_NS, 30*MINUTE_NS)
        self.assertEqual(r["selection"]["status"],"no_positive_front")

    def test_boundary_and_clock(self):
        r = scan(window([30000]*20+[30030]*20),20*MINUTE_NS,30*MINUTE_NS)
        self.assertEqual(r["selection"]["status"],"boundary_peak")
        w=window([30000]*40)
        del w["minutes"][10]
        with self.assertRaises(ValueError):
            scan(w,10*MINUTE_NS,30*MINUTE_NS)

    def test_fit_excludes_holdout(self):
        model={"onset_bounds_utc":[format_utc(0),format_utc(1000*10**9)],"speed_bounds_m_s":[295,335]}
        sites={}
        for s,d in zip(DEVELOPMENT,(3180000,6360000,9540000)):
            sites[s]={"distance_m":d,"scan":{"selection":{"phase_utc":format_utc(round((300+d/318)*10**9))}}}
        f=fit(sites,model)
        self.assertEqual(f["speed_m_s"],318)
        self.assertEqual(f["origin_utc"],format_utc(300*10**9))
        sites["KDTO"]={"distance_m":1,"scan":{"selection":{"phase_utc":format_utc(1)}}}
        self.assertEqual(fit(sites,model),f)
        sites["PGUM"]["scan"]["selection"]["phase_utc"]=None
        self.assertIsNone(fit(sites,model))

    def test_geodesic_and_rounding(self):
        self.assertAlmostEqual(distance_m((0,0),(0,90),6371000),10007543.398,places=2)
        model={"onset_bounds_utc":[format_utc(0),format_utc(60*10**9)],"speed_bounds_m_s":[295,335]}
        self.assertEqual(band(33500,model),(MINUTE_NS,3*MINUTE_NS))
