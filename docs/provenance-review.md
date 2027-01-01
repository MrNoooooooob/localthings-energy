# LocalThings Energy source provenance — review, 2027-01-02

## Scope and evidence

- Before the fresh-HA smoke test, the 13 Python integration modules matched the preserved Alpha 9.1 release candidate byte for byte. The follow-up setup discovery patch deliberately accommodates Home Assistant's actual ConfigEntryState enum and is covered by a regression test. The initial release manifest differed in repository metadata and required ordering; the corrected candidate increments the version to Alpha 9.2.
- Reviewed the publicly available [LocalThings v0.45.0](https://github.com/mbillow/localthings/tree/v0.45.0) LICENSE and its manifest, initializer, config flow, sensor, button, transport, coordinator, constants, diagnostics, entity and observe modules. The upstream MIT license is credited and reproduced in THIRD_PARTY.md as a precaution.
- Compared project Python modules with the upstream initializer, config flow, sensor, button, transport, coordinator, constants, diagnostics and entity source: normalized, non-blank, non-comment six-line windows did not match. This limited comparison is not a universal plagiarism or intellectual property guarantee.
- Imports are Python standard library, Home Assistant, its voluptuous dependency and the companion's own sibling modules. No copied upstream package, firmware, app certificate or pairing data is distributed.
- Confirmed the upstream 0.45.0 manifest version and reviewed cached has_href and observe tap/retirement signatures against the companion's use. Those private APIs can change, so live compatibility is limited to tested versions and explicitly opt-in paths.
- The independent TV/bolt mark, conceptual diagrams and synthetic setup/demo images are project assets; they do not represent official vendor branding.
- The maintained package sanity check detects common private data patterns and rejects listed private artifact types. The live charts use aggregate test counts rather than household time series.

This is a technical, scoped provenance review, not a legal opinion, proof of universal originality or proof of hardware compatibility. Contributors must identify any upstream code they add and preserve its notices. The separate clean HA test uses a synthetic source and does not establish physical TV accuracy or a new real-device pairing.
