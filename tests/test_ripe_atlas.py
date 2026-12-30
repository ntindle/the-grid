import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from grid.ripe_atlas import parse, coverage, replay


def entry(mid, name="sample"):
    return {"measurement_id": mid, "name": name,
            "query_start_s": 10, "query_stop_s": 1000}


def ping(t, packets, *, target="192.0.2.1"):
    return {"msm_id": 1001, "prb_id": 9, "timestamp": t,
            "stored_timestamp": t+100, "type": "ping", "af": 4, "proto": "ICMP",
            "dst_addr": target, "step": 240, "dup": 0, "result": packets,
            "sent": len(packets), "rcvd": sum("rtt" in p for p in packets)}


class AtlasTests(unittest.TestCase):
    def test_sparse_out_of_order_and_explicit_timeout(self):
        e = entry(1001)
        payload = [ping(500, [{"x": "*"}]), ping(20, [{"rtt": 8}, {"x": "*"}]),
                   ping(20, [{"rtt": 9}])]
        rows = parse(payload, e, 9, {}, {})
        self.assertEqual([r["source_index"] for r in rows], [1, 2, 0])
        self.assertEqual(rows[0]["median_rtt_ms"], 8)
        self.assertIsNone(rows[-1]["median_rtt_ms"])
        self.assertEqual(rows[-1]["packets"], [{"status": "timeout", "rtt_ms": None}])
        self.assertEqual(rows[0]["stored_s"], 120)
        c = coverage(rows, e)
        self.assertEqual(c["returned_records"], 3)
        self.assertEqual(c["repeated_records"], 1)
        self.assertEqual(c["inter_label_spacing_s"], {480: 1})
        self.assertEqual(c["unobserved_boundary_s"], [10, 500])
        self.assertTrue(coverage([], e)["no_returned_records"])

    def test_invalid_rows_fail_closed(self):
        for invalid in [ping(1000, [{"rtt": 1}]), ping(20, [{"error": "x"}]),
                        ping(20, [{"rtt": float("nan")}]),
                        {**ping(20, [{"rtt": 1}]), "rcvd": 0},
                        {**ping(20, [{"rtt": 1}]), "prb_id": 8}]:
            with self.subTest(), self.assertRaises(ValueError):
                parse([invalid], entry(1001), 9, {}, {})

    def test_trace_address_equality_without_addresses(self):
        e = entry(5001)
        target, router = "192.0.2.1", "198.51.100.1"
        obj = {"msm_id": 5001, "prb_id": 9, "timestamp": 30, "stored_timestamp": 50,
               "endtime": 31, "type": "traceroute", "af": 4, "proto": "UDP",
               "dst_addr": target, "result": [
                   {"hop": 1, "result": [{"from": router, "rtt": 1}]},
                   {"hop": 2, "result": [{"from": target, "rtt": 2}, {"x": "*"}]}]}
        groups, paths = {}, {}
        p = parse([ping(20, [{"rtt": 2}])], entry(1001), 9, groups, paths)
        rows = parse([obj, {**obj, "timestamp": 31}], e, 9, groups, paths)
        self.assertEqual(rows[0]["target_group"], p[0]["target_group"])
        self.assertEqual(rows[0]["reported_hop_group"], rows[1]["reported_hop_group"])
        self.assertEqual(rows[0]["end_s"], 31)
        self.assertEqual(rows[0]["hops"][-1]["packets"][0]["reported_target"], True)
        self.assertNotIn(target, json.dumps(rows))
        self.assertNotIn(router, json.dumps(rows))

    def test_pinned_replay_no_reply_is_not_score(self):
        with TemporaryDirectory() as temp:
            d = Path(temp)
            products = []
            for label, records in [("ping_jan08", [ping(i+20, [{"rtt": i+10}]) for i in range(31)]),
                                   ("target", [ping(80, [{"rtt": 50}]), ping(90, [{"x": "*"}]),
                                               ping(91, [{"rtt": 50}], target="192.0.2.2")]),
                                   ("connection", [{"msm_id": 7000, "prb_id": 9, "type": "connection",
                                                   "timestamp": 60, "stored_timestamp": 70,
                                                   "event": "disconnect", "prefix": "EXCLUDED"}])]:
                b = json.dumps(records).encode()
                file = label+".json"
                (d/file).write_bytes(b)
                products.append({**entry(7000 if label=="connection" else 1001,label),
                                 "filename": file, "bytes": len(b), "sha256": hashlib.sha256(b).hexdigest()})
            manifest = {"probe_id": 9, "products": products}
            out = replay(manifest, d)
            self.assertIsNone(out["global_p"])
            self.assertTrue(out["products"][0]["training_overlap"])
            rows = out["products"][1]["rows"]
            self.assertGreater(rows[0]["rtt_descriptive_z"], 0)
            self.assertIsNone(rows[1]["rtt_descriptive_z"])
            self.assertEqual(rows[1]["score_status"], "no_reply")
            self.assertEqual(rows[2]["score_status"], "reference_not_applicable")
            self.assertNotIn("EXCLUDED", json.dumps(out))
            (d/"connection.json").write_text("[]")
            with self.assertRaisesRegex(ValueError, "size|checksum"):
                replay(manifest, d)
