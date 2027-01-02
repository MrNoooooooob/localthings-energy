# Experimental prerelease gates — 2027.1.0-alpha.1

- [x] Source review of official LocalThings 2027.1.0 vs v0.45.0 for the cached resource lookup, session and observe tap API.
- [x] Local 101-test isolated regression suite.
- [x] New CI with actual HA Core / synthetic 2027.1.0 fixture; HACS validator and hassfest passed.
- [x] Existing live TV entries resume reporting after upgrade: one accepted fresh energy report each, journal continuity checked; no reported duplicates or rejections in the initial snapshot.
- [ ] End-to-end HACS install; physical reference validation (stable-release gate).
- [x] Explicit owner approval of this candidate for experimental publication (2027-01-02).
- [ ] Extended live observation, genuine reconnect, real-device fresh setup and verification of the published prerelease artifact after the release action.

Historical checklist below refers only to the 0.1.0-alpha.9.2 release and does not authorize or certify this candidate.

# Alpha 9.2 community pre-release gate — internal preparation

Target approved: `MrNoooooooob/localthings-energy`. Private review repository established; initial public Alpha 9.2 approved by the owner after successful provenance and clean HA Core checks on 2027-01-02.

- [x] Alpha 9.1 source preserved as historical evidence; Alpha 9.2 adds the actual HA entry-state enum fix with regression test.
- [x] HA 2026.12.4 / LocalThings 0.45.0 documented from the tested installation; conservative HACS minimum 2026.12.4, not a compatibility promise for later releases.
- [x] Live upgrade/restart observation: approximately two hours; 17 new accepted energy reports, no gaps between the observed reports, no rejected/duplicates/dropped, no reconnects or failed subscriptions. No native W observed.
- [x] German/English setup, privacy, compatibility and support docs; issue forms and independent branding.
- [x] Bilingual original README diagrams and anonymized live-test charts, with explicit limitations and no private source data.
- [x] HACS manifest, single integration directory, own documented repository and issue URL; CI workflow definitions.
- [x] MIT license selected for the owner's code and standard LICENSE installed with public account handle; preserve applicable third-party notices. Scoped source provenance review completed below.
- [x] Original LocalThings Energy wordmarks in light/dark and standard/high-resolution variants, README header; original TV/bolt icon retained.
- [x] Bilingual demo dashboard and animated four-step setup illustration use synthetic data only.
- [x] Follow-up read-only live check: 23 accepted reports, both active Push channels, no observed diagnostic errors.
- [x] Isolated suite: 94/94 on Python 3.12 and 94/94 on Python 3.13. GitHub Actions also passed the isolated suite on Python 3.12, 3.13 and 3.14.
- [x] **PRIVATE_REVIEW:** Repository created privately; initial inspected 68-file tree uploaded and Git object identities verified.
- [x] **PUBLIC_APPROVAL:** Owner explicitly approved public visibility and first experimental Alpha 9.2 on 2027-01-02 after the required provenance and fresh HA Core checks passed.
- [x] Issues, description and six repository topics: home-assistant, hacs, samsung, energy, localthings, custom-component.
- [x] Compatibility issue label created.
- [ ] Verify private vulnerability reporting availability before announcement.
- [x] **PRIVATE_CI:** Alpha 9.2 passed [95 isolated tests on Python 3.12/3.13/3.14](https://github.com/MrNoooooooob/localthings-energy/actions/runs/53215786401) and [hassfest](https://github.com/MrNoooooooob/localthings-energy/actions/runs/53215786198). HACS explicitly refused private visibility; public HACS is a separate open gate. Duplicate translation warning strings remain unchanged; no validation bypass.
- [x] Official [public HACS validation and hassfest](https://github.com/MrNoooooooob/localthings-energy/actions/runs/53218315758) passed for the exact published tag; HACS reports all 10 checks passed with a non-blocking missing-categories warning.
- [ ] **PUBLIC_HACS:** End-to-end actual HACS custom-repository download, installation and setup in a separate test system remain pending. Do not announce broad validated availability yet.
- [x] **FRESH_SETUP:** Actual clean HA Core 2026.12.4 installation and setup with a synthetic LocalThings adapter passed [CI run](https://github.com/MrNoooooooob/localthings-energy/actions/runs/53215786180), including the entry-state fix, real config flow and sensors, consent, duplicate protection, simulated reconnect, unload/reload and journal persistence. 95 isolated tests. Real TV pairing/reconnect and live Bridge/Direct are separate open evidence gates.
- [x] **PROVENANCE:** Scoped source provenance and upstream MIT notice reviewed; original integration module bytes compared with preserved candidate; see [review](provenance-review.md). Further cross-version live transport tests remain open. No legal assurance of universal originality.
- [ ] Review live Bridge/Direct and upstream API/firmware matrix before claiming support.
- [ ] Independent physical reference measurements, including standby; no promotion of provisional statistics or claims of native W.
- [x] Repository switched to public and [Alpha 9.2 prerelease](https://github.com/MrNoooooooob/localthings-energy/releases/tag/0.1.0-alpha.9.2) published with matching manifest tag, clearly labeled experimental. No stable release or default-catalog listing.
- [ ] Test new upstream LocalThings 2027.1.0 compatibility before extending the experimental adapter allowlist.
- [ ] Add to HACS default catalog only after compatibility, support and validated installation criteria are met.

The public HACS step cannot be performed on the private repository (see the HACS general requirements below). The pre-publication gate therefore requires private CI, a clean manual installation of the exact source, scope/provenance review and explicit owner approval; the public HACS gate must pass before wider promotion.

Physical accuracy remains a stable-release gate; an explicitly approved experimental alpha must never claim accurate billing measurement. Public alpha is intended for experienced volunteer testers, not the broad release as a calibrated meter. A release must have a real repository URL/support channel. The root ZIP is a source review package; HACS downloads from the repository after publication, not this ZIP.

Official references: https://www.hacs.xyz/docs/publish/start/ , https://www.hacs.xyz/docs/publish/integration/ , https://www.hacs.xyz/docs/publish/include/ , https://contributors.home-assistant.io/core/integrations/manifest/ .
