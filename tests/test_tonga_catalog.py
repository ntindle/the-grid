import json
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from grid import neumayer
from grid.replay import format_utc, utc_ns
from grid.tonga_catalog import BASELINE_END, START, MINUTE, catalogue, contrasts, extrema


def trace(values, start=START):
    return [(utc_ns(start)+i*MINUTE, {"a": Decimal(str(x))} if x is not None else {},
             Decimal(str(x)) if x is not None else None) for i,x in enumerate(values)]


def model(lo,hi,pred):
    return [{"branch":"minor_1","lo_ns":lo,"hi_ns":hi,"prediction_ns":pred}]


class TestCatalog(unittest.TestCase):
    def test_signed_plateaus_and_gap(self):
        t=trace([0,2,2,0,-1,0,None,9,0,1,0])
        self.assertEqual(list(extrema(t)),[(1,2,"rise"),(4,4,"fall"),(9,9,"rise")])

    def test_context_invariant_and_first_not_nearest(self):
        base=([0,1,-1,0]*360)
        target=[0,9,0,12,0,-10,0]
        t=trace(base+target)
        lo=utc_ns(BASELINE_END)
        r=catalogue(t,model(lo,lo+6*MINUTE,lo+3*MINUTE))
        self.assertEqual(r["first_pass"]["status"],"selected_proxy")
        self.assertEqual(r["first_pass"]["earliest_elevated_positive_extremum"]["start_utc"],format_utc(lo+MINUTE))
        q=catalogue(t,model(lo+3*MINUTE,lo+6*MINUTE,lo+3*MINUTE))
        self.assertEqual([(c["start_utc"],c["kind"],c["contrast_hpa"],c["baseline_robust_z"]) for c in q["candidates"]],
                         [(c["start_utc"],c["kind"],c["contrast_hpa"],c["baseline_robust_z"]) for c in r["candidates"]])
        self.assertEqual(q["trace"],r["trace"])
        self.assertEqual(q["first_pass"]["earliest_elevated_positive_extremum"]["start_utc"],format_utc(lo+3*MINUTE))
        json.dumps(r,allow_nan=False)

    def test_missing_baseline_or_band(self):
        lo=utc_ns(BASELINE_END)
        m=model(lo,lo+6*MINUTE,lo+3*MINUTE)
        self.assertEqual(catalogue(trace([0]*1440+[0,9,0,12,0,-10,0]),m)["first_pass"]["status"],"unscoreable_baseline")
        r=catalogue(trace([0,1,-1,0]*360+[None,9,0,12,0,-10,0]),m)
        self.assertEqual(r["first_pass"]["status"],"incomplete_band")
        self.assertIsNotNone(r["first_pass"]["earliest_elevated_positive_extremum"])

    def test_neumayer_parser_and_contrast(self):
        h=["Date/Time"]+["unused"]*11+[neumayer.HEADER]*2+["unused"]*4
        meta="/* DATA DESCRIPTION:\n"+ "\n".join("\tStation pressure [hPa] (PoPoPoPo) * "+x for x in neumayer.IDENTITIES)+"\n*/\n"
        rows=[]
        for i in range(20):
            if i==6: # missing row across both slots
                continue
            raw="1000.0" if i<10 else "1001.0"
            rows.append("\t".join([f"2022-01-15T00:{i:02d}:00"]+[""]*11+[raw,"1002.0" if i<10 else "1003.0"]+[""]*4))
        with TemporaryDirectory() as d:
            path=Path(d)/"polar.tab"
            path.write_text(meta+"\t".join(h)+"\n"+"\n".join(rows)+"\n")
            headers,records=neumayer.read_neumayer(path,month="2022-01")
            w=neumayer.window_report(headers,records,"2022-01-15T00:00:00Z","2022-01-15T00:20:00Z")
            self.assertEqual(w["present_labels"],19)
            self.assertEqual(w["minutes"][6]["source_rows"],[])
            self.assertEqual(w["minutes"][10]["slots"][neumayer.CHANNELS[0]]["raw"],"1001.0")
            t=contrasts(w,neumayer.CHANNELS,source="neumayer")
            self.assertIsNone(t[10][2])
            self.assertEqual(t[12][2],Decimal("0.6"))
            path.write_text(meta.replace(neumayer.IDENTITIES[0],"unknown")+"\t".join(h)+"\n"+"\n".join(rows)+"\n")
            with self.assertRaisesRegex(ValueError,"sensor identity"):
                neumayer.read_neumayer(path,month="2022-01")

    def test_asos_conversion_and_single_support(self):
        w={"minutes":[{"utc_label":format_utc(i*MINUTE),
            "slots":{"a":{"status":"numeric","milli_inhg":30000 if i<5 else 30010},
                     "b":{"status":"missing","milli_inhg":None}}} for i in range(10)]}
        t=contrasts(w,("a","b"),source="asos")
        self.assertEqual(t[5][2],Decimal("0.338638866667"))
        self.assertEqual(list(t[5][1]),["a"])
