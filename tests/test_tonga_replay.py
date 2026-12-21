import importlib.util
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from grid.replay import utc_ns
from grid.tonga_replay import fiji_response, read_pressure


@unittest.skipUnless(importlib.util.find_spec("obspy"), "obspy not installed")
class PressureTraceTests(unittest.TestCase):
    def test_native_phase_cadence_and_identity(self):
        from obspy import Trace, UTCDateTime

        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "trace.mseed"
            trace = Trace(np.array([20, 30, 40], dtype=np.int32), header={
                "network": "II", "station": "MSVF", "location": "00", "channel": "LDI",
                "starttime": UTCDateTime("2022-01-15T00:00:00.250Z"), "sampling_rate": 1})
            trace.write(str(path), format="MSEED")
            kwargs = dict(seed_id=trace.id, step_s=1, channel="test", network="test",
                          units="counts", source="synthetic")
            series = read_pressure(path, **kwargs)
            np.testing.assert_array_equal(series.time_ns,
                                          trace.stats.starttime.ns + np.arange(3) * 10**9)
            np.testing.assert_array_equal(series.values, [20, 30, 40])
            with self.assertRaises(ValueError):
                read_pressure(path, **(kwargs | {"seed_id": "II.MSVF.10.LHZ"}))
            with self.assertRaises(ValueError):
                read_pressure(path, **(kwargs | {"step_s": 60}))


class FijiResponseTests(unittest.TestCase):
    xml = """<FDSNStationXML xmlns="http://www.fdsn.org/xml/station/1">
      <Created>date-to-change</Created><Network code="II"><Station code="MSVF">
      <Channel code="LDI" locationCode="00" startDate="2022-01-01T00:00:00"
               endDate="2022-02-01T00:00:00Z">
      <SampleRate>1</SampleRate><Response>
      <InstrumentSensitivity><Value>10</Value></InstrumentSensitivity>
      <Stage number="1"><Coefficients>
      <InputUnits><Name>Pa</Name></InputUnits><OutputUnits><Name>counts</Name></OutputUnits>
      </Coefficients><StageGain><Value>10</Value></StageGain></Stage>
      </Response></Channel></Station></Network></FDSNStationXML>"""

    def test_exact_epoch_stream_and_response(self):
        time = [utc_ns("2022-01-15T00:00:00Z"), utc_ns("2022-01-16T00:00:00Z")]
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "response.xml"
            path.write_text(self.xml)
            digest, gain = fiji_response(path, time)
            self.assertEqual(gain, 10)
            path.write_text(self.xml.replace("date-to-change", "another-date"))
            self.assertEqual(fiji_response(path, time), (digest, gain))
            path.write_text(self.xml.replace("<Value>10", "<Value>20"))
            self.assertNotEqual(fiji_response(path, time)[0], digest)
            path.write_text(self.xml)
            with self.assertRaises(ValueError):
                fiji_response(path, [time[0], utc_ns("2022-02-01T00:00:00Z")])
            path.write_text(self.xml.replace('code="LDI" locationCode="00"',
                                             'code="LHZ" locationCode="10"'))
            with self.assertRaises(ValueError):
                fiji_response(path, time)
