# Community compatibility matrix

**Scope: TVs only.** Other Samsung device types (washing machines, refrigerators, air conditioners, etc.) are not automatically enrolled. LocalThings authorization support does not imply Energy support.

| Public model | HA | LocalThings | Source | Alpha 9.1 evidence | Native W | Physical reference |
|---|---|---|---|---|---|---|
| GQ85QN90FATXZG | 2026.12.4 | 0.45.0 | Push | Upgrade/restart; 11 accepted reports at follow-up | Not observed | Pending |
| GQ55QN85CATXZG | 2026.12.4 | 0.45.0 | Push | Upgrade/restart; 12 accepted reports at follow-up | Not observed | Pending |

These entries are model-level testing observations, not a guarantee of other devices, variants, firmware or installations. No device serial, UUID, network address, location, user name, timestamp trace or household energy totals are included. Firmware coverage is not yet established. Neither device was newly configured through the Alpha 9.1 wizard.

## Adapter support

- Bridge uses existing, enabled upstream TV energy and timestamp sensors; it takes precedence when present. New versions still need actual validation.
- Experimental Push and Direct in the published Alpha 9.2 are limited to profiles for LocalThings 0.44.0 and 0.45.0. The 2027.1.0-alpha.1 candidate adds the exact source-reviewed 2027.1.0 profile; physical live verification is pending. Only Push on 0.45.0 has current two-model live evidence here. 0.44.0 and Direct remain unverified in a live community installation.
- Other adapter versions or missing/ambiguous sources stop safely rather than guessing.
- **LocalThings 2027.1.0 (new calendar versioning) is not in the Alpha 9.2 allowlist.** Initial source review confirms the named tap and retirement methods still exist, but coordinator/observe/transport changed and behavior must be validated before enabling the adapter. Do not assume compatibility or upgrade a working experimental Push installation solely on that basis.

## Help extend the matrix

Use the GitHub compatibility issue form after publication. Report only public model number, optional firmware version, version combination, source and anonymized counts, setup outcome, timing ranges and native/physical-reference status. No actual household trace is needed.
