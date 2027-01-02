# Community compatibility matrix

**Scope: TVs only.** Other Samsung device types (washing machines, refrigerators, air conditioners, etc.) are not automatically enrolled. LocalThings authorization support does not imply Energy support.

| Public model | HA | LocalThings | Source | Alpha 9.1 evidence | Native W | Physical reference |
|---|---|---|---|---|---|---|
| GQ85QN90FATXZG | 2026.12.4 | 0.45.0 | Push | Upgrade/restart; 11 accepted reports at follow-up | Not observed | Pending |
| GQ55QN85CATXZG | 2026.12.4 | 0.45.0 | Push | Upgrade/restart; 12 accepted reports at follow-up | Not observed | Pending |

These entries are model-level testing observations, not a guarantee of other devices, variants, firmware or installations. No device serial, UUID, network address, location, user name, timestamp trace or household energy totals are included. Firmware coverage is not yet established. Neither device was newly configured through the Alpha 9.1 wizard.

## Current calendar-version compatibility

LocalThings now uses [calendar versioning](https://github.com/mbillow/localthings/releases/tag/2027.1.0) (`YYYY.M.RELEASE`). The newer Energy development series follows it.

| Energy version | Upstream LocalThings | Status |
|---|---|---|
| 2027.1.0-alpha.1 | 2027.1.0 | Experimental prerelease: source reviewed; 101 isolated tests, fresh HA Core with synthetic adapters, HACS and hassfest passed. Two existing live Push entries attached successfully, each accepted a fresh energy report and retained its journal. Extended stability, genuine reconnect and physical reference validation pending. |
| 0.1.0-alpha.9.2 | 0.44.0 / 0.45.0 | Published experimental legacy profiles. Not compatible with LocalThings 2027.1.0 for Push/Direct. |

The model table above is historical live evidence from the older LocalThings release. It does not imply validated energy accuracy under a later release.

## Adapter support

- Bridge uses existing, enabled upstream TV energy and timestamp sensors; it takes precedence when present. New versions still need actual validation.
- Experimental Push and Direct have exact version profiles. The unreleased calendar-version Energy candidate adds 2027.1.0, while retaining the legacy profiles. Direct and the legacy 0.44.0 profile remain unverified on real TVs.
- Other adapter versions or missing/ambiguous sources stop safely rather than guessing.
- Future calendar releases are not automatically supported. Wait for a compatible, published Energy version before upgrading an experimental Push/Direct installation.

## Help extend the matrix

Use the GitHub compatibility issue form after publication. Report only public model number, optional firmware version, version combination, source and anonymized counts, setup outcome, timing ranges and native/physical-reference status. No actual household trace is needed.
