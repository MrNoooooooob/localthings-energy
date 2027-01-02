# LocalThings Energy

![LocalThings Energy brand: television and lightning bolt](docs/media/brand-header.png)

Local energy observations for Samsung TVs that are already configured in [LocalThings](https://github.com/mbillow/localthings) in Home Assistant.

**Development branch: 2027.1.0-alpha.1 (not released).**

**[Alpha 9.2 — public experimental pre-release](https://github.com/MrNoooooooob/localthings-energy/releases/tag/0.1.0-alpha.9.2).** Independent extension; not an official product of LocalThings or Samsung. The official HACS repository validator passed all 10 checks. End-to-end HACS installation and physical reference validation remain pending. [Deutsch](docs/README-de.md) · [Compatibility](docs/compatibility.md) · [Test evidence](docs/test-results.md).

## How it works

![Setup: LocalThings authorization, Energy wizard, and local energy sensors](docs/media/setup-en.png)

1. Install **LocalThings** and add your TV there using the existing authorization workflow.
2. Install **LocalThings Energy** separately.
3. Add LocalThings Energy in Home Assistant. Its setup assistant finds eligible, already-configured LocalThings TVs. One ready TV is preselected; if several are available, choose one and repeat for the others.
4. Confirm the recommended energy source and optionally enable experimental average power. No new account, extraction of keys, network scan or separate Samsung pairing is carried out by this extension.

![Animated conceptual setup walkthrough](docs/media/setup-walkthrough-en.gif)

This is an illustrated workflow, not a video of a completed new-device setup.

This is energy observation, not an alternative to LocalThings. Bridge uses existing enabled upstream energy and timestamp sensors where available. Experimental Push or Direct reads use supported upstream profiles and require explicit consent; they may affect SmartThings Energy. Only one observer should be active per device.

## What you get

![Example dashboard with clearly labeled synthetic demo data, not a live Home Assistant screenshot](docs/media/dashboard-demo-en.png)

This illustrative dashboard uses invented sample values solely to demonstrate the sensor types; it is not included as a live dashboard or evidence of energy accuracy.

| Entity | Meaning |
|---|---|
| Preferred power (W) | Valid native power first; otherwise opt-in experimental average |
| Native power (W) | Actual reported power with explicit compatible unit, not a fallback |
| Experimental average (W) | Reported Wh × 3600 / interval seconds |
| Reported energy (Wh) | Value reported for the observed energy resource |
| Provisional energy (kWh) | Accumulated accepted interval evidence, not confirmed billing statistics |
| Quality and diagnostics | Source, timestamps, freshness, interval, reception counters, historical-only latest valid power |

Samsung reports in the two observed test profiles roughly every 15 minutes, with a further reporting delay of roughly 15 minutes. Cadence is learned for new entries from consistent timestamps (typically four samples); it may take around an hour until the first average is available. The average is not an instantaneous measurement. A valid zero is retained; missing, stale or contested readings are not filled with invented values.

The last valid preferred-power reading is also held as a **historical diagnostic** only in the current runtime. It does not become a new live reading after expiry or rebind, and is not restored into the live state after a restart. No stale extrapolation or automatic promotion to verified statistics. Physical meter comparison and time-window semantics are still pending. Costs can be configured later in advanced options; no tariff by default.

## Installation after the public alpha is available

**Prerequisites:** Home Assistant 2026.12.4 or newer (conservative distribution floor, only 2026.12.4 tested), compatible LocalThings installed and authorized, and a TV in the existing LocalThings device registry. Review the [compatibility matrix](docs/compatibility.md). The published Alpha 9.2 is limited to LocalThings 0.44.0 and 0.45.0. This development candidate adds an exact, source-reviewed profile for LocalThings 2027.1.0; live verification and new CI are pending. Only 0.45.0 Push has prior live evidence. Unknown versions remain blocked. Bridge requires matching enabled upstream sensors; availability is not guaranteed.

### HACS custom repository

The repository is at `https://github.com/MrNoooooooob/localthings-energy`. These steps require a public release and remain subject to the HACS installation gate. It will not be in the default catalog initially.

1. Open HACS → Custom repositories, add that URL with type **Integration**.
2. Open LocalThings Energy and select the explicitly marked alpha pre-release (test releases may need to be enabled). Do not use it as a stable release.
3. Download; check your Home Assistant configuration and restart when brief automation downtime is acceptable.
4. Settings → Devices & services → Add integration → LocalThings Energy. Follow the [guided setup](docs/setup.md).

### Manual method (reviewers/testers)

Back up the existing configuration, integration folder if present, and private journal directory. Extract the source archive; copy only `custom_components/localthings_energy/` into the HA configuration directory's `custom_components/`. Do not copy the repository root or mix old and new files. Run configuration check before restarting. No pre-shared keys or pairing files belong in this repository. For rollback, restore the previous integration folder and check Core configuration before restarting; leave all journals intact.

## Configuration guide

See [English setup](docs/setup.md) or [Deutsche Anleitung](docs/setup-de.md). In Home Assistant's UI add a separate entry for each TV. Already configured devices are excluded to avoid duplicate journals. Passive Bridge is preferred; do not enable a competing energy subscriber. A fresh entry learns the observed cadence; upgrades preserve existing configuration, sensor IDs and journal paths. Legacy R5.37 import is opt-in and accepts only known device-specific data as unverified. If setup stops, check LocalThings availability, versions, device type and available energy source; do not keep adding duplicate entries.

## Evidence and limitations

![Alpha 9.1: 17 accepted reports from two TVs, measurement spacing of 910–911 seconds, and zero recorded transport or ingestion errors during the observation](docs/media/evidence-en.png)

The chart presents aggregated live-test counts, not a reconstruction of household energy use or a calibrated power measurement.

- 95 isolated tests passed on the Alpha 9.2 candidate (94 historical 9.1 tests plus the real HA entry-state regression). The diagrams and synthetic dashboard/GIF can be regenerated with `python3 tools/render_readme_graphics.py` and `python3 tools/render_demo.py`; the wordmarks and header can be regenerated with `python3 tools/render_brand.py` (Pillow and DejaVu Sans fonts required).
- Two TV models received 17 new reports in the initial post-restart live test (~2 h 9 min); no missed observed intervals, rejected or duplicates. A subsequent read-only snapshot showed 23 accepted reports since start, both push channels receiving and zero reported transport/ingestion errors. See the [anonymized test results](docs/test-results.md).
- Fresh installation and setup flows passed in actual Home Assistant Core 2026.12.4 using a synthetic LocalThings adapter; see [CI smoke result](https://github.com/MrNoooooooob/localthings-energy/actions/runs/53215502097).
- Real TV pairing, genuine hardware reconnect, real HACS custom-repository installation, additional models/firmware and independent physical accuracy are not yet proven.
- The prototype is not a calibrated meter. Do not feed provisional values into confirmed energy or billing totals. The confirmed-statistics gate is locked.
- [Reference validation](docs/reference-validation.md) explains the optional independent measurement procedure, which tests possible timestamp-window orientations and can produce an inconclusive outcome.

## Contributing and support

See [Contributing](CONTRIBUTING.md), [Security and privacy](SECURITY.md), [upstream attribution](THIRD_PARTY.md) and [release checklist](docs/release-checklist.md).
Use the repository's bug or compatibility forms. Do not include OwnerPSKs, certificates, account details, IP/MAC addresses, serials, UUIDs, home configuration, tokens, full logs, backups or raw consumption data. Credentials and journals stay in your household. The optional local CSV export and reference capture may contain private household time-series; keep them private.

## Development

From this repository root:
```bash
python3 -B -m unittest discover -s tests -v
python3 -B tools/check_release.py
```

The isolated tests do not prove transport compatibility. The separate real HA Core smoke test covers config flow and lifecycle with synthetic sources, not live appliances. The initial GitHub Actions isolated test matrix passed on Python 3.12, 3.13 and 3.14. [Official public HACS validation](https://github.com/MrNoooooooob/localthings-energy/actions/runs/53218315758) passed all 10 checks, as did hassfest. A non-blocking missing-categories warning remains. Actual HACS custom-repository installation is still a separate gate. The project is prepared under the [MIT License](LICENSE), using the public GitHub handle in the copyright notice. Publication is a separate decision and is not authorized by the presence of a license. The final [release gates](docs/release-checklist.md) remain open. See the [maintainer runbook](docs/maintainer-release.md) for private review and public-alpha staging.
