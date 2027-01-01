# Alpha 9.1 stability evidence

94/94 isolated tests (77 prior + 17 new): real temporary SQLite journal, simulated runtime/push and clock, metadata-only messages, rebind, stale readings, zero native readings, conflict retirement, duplicate and queue-overflow safety, recovery, restart, direct-read cadence, registry entry lookups and subscription counters. Calculation, stream, journal, migration and source-selection modules remain unchanged.

## Live upgrade/restart observation (2027-01-01)

![Aggregated observation: accepted samples, sample spacing and diagnostic counters](media/evidence-en.png)

Home Assistant 2026.12.4 with LocalThings 0.45.0 and two compatible TV models: approximately 2 h 9 min after restart.
- 8 and 9 accepted new reports, respectively; 17 combined.
- Successive measurement/receipt spacing: 910–911 s. Observed measurement-to-receipt delay: approximately 15 minutes.
- Both push channels attached, no reconnects, rejected, duplicates, dropped or subscription failures visible; no matching system log errors for LocalThings.
- One empty message on each channel during startup before the first valid measurement; no fabricated sample. Live preferred power recovered, and the historical-only diagnostic was populated.
- Provisional accumulated energy increased by the matching number of journal entries. No native W readings; independent physical accuracy and energy-window semantics remain unverified.

The 15 successive measurement gaps comprise 10 gaps of 910 seconds and 5 gaps of 911 seconds. The accompanying charts use only these combined counts and per-TV accepted report counts (8 and 9). Zero counters describe this observation only, not a stress test of reconnects.

| Metric | Observed |
|---|---:|
| TV A accepted reports | 8 |
| TV B accepted reports | 9 |
| 910-second measurement gaps | 10 |
| 911-second measurement gaps | 5 |
| Duplicate / rejected / dropped reports | 0 / 0 / 0 |
| Reconnects / subscription failures | 0 / 0 |

## Follow-up read-only snapshot (same day)

The counters had progressed to 11 and 12 accepted new reports, 23 combined since start. Both entries were loaded; both Push channels were attached and receiving. Both reported an observed interval of 910 seconds, a measurement-to-receipt delay near 15 minutes, and zero duplicates, rejected reports, dropped reports, reconnects and subscription failures. No matching Energy warnings/errors were returned by the Home Assistant system-log query. Both preferred-power sensors reported experimental averages; native power remained unavailable. This is a snapshot, not a new continuous observation or a physical calibration. The earlier charts are unchanged because the 15 measured gaps are from the initial observation.

Only aggregate technical outcomes are included, not household values, exact times, journals or identifiers. The duplicate-prevention path worked live under Alpha 9.0. Alpha 9.1 did not experience a real disconnect in this test, so recovery after a real interruption and a fresh-device setup remain pending. The 94 tests use isolated synthetic fixtures and HA test doubles, not an actual new HA installation.

## Initial private GitHub Actions run

The isolated test suite and package check passed on Python 3.12, 3.13 and 3.14. The official HACS action returned an explicit private-repository error; this is not a successful HACS validation. Hassfest reported the manifest key ordering error and two duplicate translation-string warnings. The manifest order has been corrected and added as a recurring local package check. The translation strings were left unchanged to preserve their already-tested runtime behavior; the new CI results must be reviewed before closing the private gate.

See the [isolated run](https://github.com/MrNoooooooob/localthings-energy/actions/runs/53212595302) and [validation run](https://github.com/MrNoooooooob/localthings-energy/actions/runs/53212595337).

## Corrected private CI run

After the manifest ordering correction the [isolated tests and package checks](https://github.com/MrNoooooooob/localthings-energy/actions/runs/53212946901) again passed on all three Python versions. The [hassfest job](https://github.com/MrNoooooooob/localthings-energy/actions/runs/53212946829) passed. The HACS job still failed solely because the repository is private; the public acceptance test remains mandatory. This review does not install or change Home Assistant.

## Alpha 9.2 candidate: actual clean HA Core smoke test

The 95th isolated test reproduces the real HA ConfigEntryState enum. The discovery fix and tests passed in [GitHub CI](https://github.com/MrNoooooooob/localthings-energy/actions/runs/53215502097), using the actual HA Core 2026.12.4 container from the official image, a new temporary config and no network. LocalThings was represented by synthetic test entries; no physical television, credentials or production data were used. Both scenarios passed: missing dependency, single/multiple TV selection, cancellation, passive Bridge, explicit Push consent, actual HA energy/native W entity states, zero, isolation, duplicate prevention, synthetic reconnect, unload, reload, stable entity identity, journal persistence, unknown upstream version rejection. Real hardware connection/recovery, HACS install and physical accuracy remain unverified. Historical live results and figures above belong to Alpha 9.1.
