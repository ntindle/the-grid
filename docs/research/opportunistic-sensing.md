# Opportunistic planetary sensing

These are research hypotheses, not established detection capabilities. Seek aggregate, consented or public measurements; do not collect personal trajectories, private imagery or identifiers unnecessarily.

| Source | Observable | Major confounders |
|---|---|---|
| Phones, watches, vehicles, agricultural robots | Inertial, magnetic, pressure and GNSS residuals | Motion, device calibration, shared GNSS |
| Dashcams, webcams, traffic and security cameras | Optical flashes and illumination | Exposure, weather, compression, clock errors |
| CMOS sensors (opt-in dark frames) | Particle tracks and transient pixel events | Hot pixels, thermal noise, radiation background |
| Consumer weather stations, thermostats | Pressure and temperature | Indoor effects, calibration, weather |
| Earbuds and acoustic sensors | Acoustic transients | Local sound, privacy, microphone response |
| Solar inverters and generation records | Irradiance and electrical residuals | Clouds, curtailment, grid behavior |
| ECC memory, FPGA and spacecraft upset counters | Radiation-sensitive error rates | Workload, hardware, firmware, temperature |
| NTP/PTP servers | Clock offset and frequency residuals | Latency, reference clock dependencies |
| Instrumented optical fiber | Phase, strain, vibration | Traffic, temperature, interrogator configuration |
| Satellite terminals and radio receivers | Link strength, phase, timing | Interference, weather, shared transmitters |
| ADS-B, AIS and orbital catalogs | Navigation and orbit residuals | Spoofing, maneuvers, coverage |
| Internet routing, outages, grid telemetry | Downstream infrastructure disturbances | Maintenance, demand, shared providers |
| Public eyewitness reports | Corroborating flashes or sounds | News contagion, population, reporting bias |

## Experimental approaches

- Passive planetary interferometry: use known transmitters and geographically distributed receivers to compare phase, frequency, amplitude and arrival-time residuals. Model ionosphere, clock offsets and transmitter dependencies.
- Mass optical photometry: normalize fixed cameras and solar sensors, compare illumination across regions and annotate or model weather, exposure and lightning.
- Radiation proxy studies: compare aggregate hardware upset and CMOS event rates with calibrated particle monitors, controlling device exposure and workload.
- Clock residual studies: compare independent clock families rather than counting clients of one reference as independent.
- Fiber sensing: use existing instrumented cables where access and calibration permit; ordinary fiber traffic is not automatically a strain measurement.

For each proposal establish physical coupling, sensitivity, timing, spatial coverage, access, licensing, privacy, confounders and independent controls. Replay known events before interpreting unexplained anomalies. Non-detection and failed qualification are useful outcomes.
